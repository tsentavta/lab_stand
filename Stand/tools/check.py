"""Проверка экспортированной схемы через штатную библиотеку ngspice в KiCad."""
from pathlib import Path
import ctypes as c
import os, re, sys, math, csv, subprocess

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
BIN=Path(os.environ.get("KICAD_BIN",r"C:\Program Files\KiCad\10.0\bin"))
out=ROOT/"checks"
out.mkdir(exist_ok=True)
cli=BIN/"kicad-cli.exe"
if '--export' in sys.argv:
    import coupling,fet_link,bjt_link
    bjt_link.export(cli)
    fet_link.export(cli)
    coupling.export(cli)
    for args in [['erc','--exit-code-violations','-o','checks/erc.rpt'],
                 ['export','netlist','--format','kicadxml','-o','checks/Stand.xml'],
                 ['export','netlist','--format','spice','-o','checks/Stand.cir'],
                 ['export','pdf','--no-background-color','--exclude-pdf-property-popups','-o','Stand.pdf']]:
        subprocess.run([cli,'sch',*args,'Stand.kicad_sch'],check=True)

dllpath=os.add_dll_directory(str(BIN))
ng=c.CDLL(str(BIN/'ngspice.dll'))
messages=[]
@c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
def log(s,i,u):
    messages.append(s.decode('utf-8','replace'))
    return 0
@c.CFUNCTYPE(c.c_int,c.c_int,c.c_bool,c.c_bool,c.c_int,c.c_void_p)
def escape(status,immediate,quit_,id_,u):
    messages.append('Exit '+str(status))
    return 0
ng.ngSpice_Init.argtypes=[c.c_void_p]*7
ng.ngSpice_Circ.argtypes=[c.POINTER(c.c_char_p)]
ng.ngSpice_Command.argtypes=[c.c_char_p]
ng.ngSpice_AllVecs.argtypes=[c.c_char_p]
ng.ngSpice_AllVecs.restype=c.POINTER(c.c_char_p)
ng.ngSpice_CurPlot.restype=c.c_char_p
class Vector(c.Structure):
    _fields_=[('name',c.c_char_p),('type',c.c_int),('flags',c.c_short),
              ('data',c.POINTER(c.c_double)),('comp',c.c_void_p),('size',c.c_int)]
ng.ngGet_Vec_Info.argtypes=[c.c_char_p]
ng.ngGet_Vec_Info.restype=c.POINTER(Vector)
if ng.ngSpice_Init(log,None,escape,None,None,None,None):raise RuntimeError('ngSpice_Init')
netlist=(out/'Stand.cir').read_text('utf8')
def solve(deck):
    messages.clear()
    lines=[x.encode('utf8') for x in deck.splitlines() if x.strip()]
    circuit=(c.c_char_p*(len(lines)+1))(*lines,None)
    if ng.ngSpice_Circ(circuit) or ng.ngSpice_Command(b'run'):
        raise RuntimeError('\n'.join(messages))
    plot=ng.ngSpice_CurPlot()
    # Неудача промежуточного метода допустима только при явном успехе следующего.
    recovered=any(re.search(r'stepping completed|Transient op finished successfully',m,re.I)
                  for m in messages) and any(re.search(r'No. of Data Rows\s*:\s*1\s*$',m) for m in messages)
    trouble=[m for m in messages if re.search(r'\b(error|failed|singular|fatal|aborted|exit)\b',m,re.I)
             and not (recovered and re.search(r'Warning: .*stepping failed',m,re.I))]
    if not plot or not plot.startswith(b'op') or trouble:
        ng.ngSpice_Command(b'destroy all')
        ng.ngSpice_Command(b'remcirc')
        raise RuntimeError('\n'.join(messages))
    names=ng.ngSpice_AllVecs(plot)
    vectors={}
    i=0
    while names[i]:
        v=ng.ngGet_Vec_Info(names[i])
        if v and v.contents.size and v.contents.data:
            vectors[names[i].decode().lower()]=v.contents.data[0]
        i+=1
    ng.ngSpice_Command(b'destroy all')
    ng.ngSpice_Command(b'remcirc')
    return vectors

def variant(**params):
    deck=netlist
    for key,value in params.items():
        deck,n=re.subn(rf'(?i)\b{key}=[^ \t\n]+',f'{key}={value}',deck)
        if n!=1: raise ValueError(key)
    return deck

def resistor(deck,ref,ohm):
    # Изменение тестовой вставки только в памяти, не в проекте.
    if ref in ('R2','R3','R4'):
        key={'R2':'rtest','R3':'rgtest','R4':'rdtest'}[ref]
        deck,n=re.subn(rf'(?i)\b{key}=\S+',f'{key}={ohm}',deck)
        if n!=1: raise ValueError(ref)
        return deck
    deck,n=re.subn(rf'(?im)^({ref}\s+\S+\s+\S+)\s+\S+',rf'\g<1> {ohm}',deck)
    if n!=1: raise ValueError(ref)
    return deck

def reference(params,loads):
    """Решение узловых уравнений. На входе делителя течёт (0,9 U − 0,5) мкА."""
    fet=params.get('lab',2)==2
    def load(name,default):
        x=loads.get(name,default)
        return 1e12 if x=='1T' else x
    def point(ch,z,s,upper):
        u=max(0,min(params.get('u_e'+ch,2 if ch=='1' else 10),upper))
        limit=float(params.get('i_e'+ch,'10m').removesuffix('m'))/1000
        g=1/z+.9e-6
        m=min((u+.5e-6*s)/(1+s*g),(limit+.5e-6)/g)
        return m,m+(s-.001)*(m*g-.5e-6),m/z
    rg=load('R3',1e6)
    e1,_,ig=point('1',rg+.002 if fet else math.inf,.001,10)
    ug=params.get('pol',-1)*rg*ig if fet else 0
    z=load('R4',2000)+.5 if fet else load('R2',1500)+.5+load('RJP1',.001)
    s=.003 if fet else .003+1000+load('RJP2',.001)
    v2,e2,i=point('2',z,s,10 if fet else 25)
    return (e1,ug,e2,v2,1000*i if fet else 0,0 if fet else 1000*i)

def validate(title,params,loads):
    deck=variant(**dict(dict(lab=2,dut=0,fet=0,bjt=0,u_e1=2,u_e2=10),**params))
    for k,r in loads.items():deck=resistor(deck,k,r)
    v=solve(deck)
    actual=(v['xv1.read'],v['/gate']-v['/source'],v['/e2_p']-v['/e2_n'],v['xv2.read'],v['xa1.read'],v['xa2.read'])
    target=reference(params,loads)
    errors=[]
    for i,(val,want) in enumerate(zip(actual,target)):
        # При отключённом S1 разность потенциалов на плавающих клеммах не измеряется.
        if i==1 and params.get('lab',2)!=2:
            errors.append(0.)
            continue
        if not math.isclose(val,want,abs_tol=1e-4):
            raise AssertionError((title,i,val,want))
        errors.append(abs(val-want))
    for k in ['1','2']:
        for pin in ('ap','an'):
            x=v['xv'+k+'.'+pin]-v['/e1_n' if k=='1' else '/v2_n']
            if not 0<x<5:raise AssertionError((title,k,pin,x))
    return actual,max(errors[:4]),max(errors[4:])/1000

def run():
    tests=[
        ('ЛР2, исходный режим',{},{}),
        ('ЛР2, смена знака',{'pol':1},{}),
        ('ЛР2, перестройка E1',{'u_e1':7},{}),
        ('ЛР2, перестройка E2',{'u_e2':5},{}),
        ('ЛР2, пределы напряжения',{'u_e1':15,'u_e2':25},{}),
        ('ЛР2, нулевые уставки',{'u_e1':0,'u_e2':0},{}),
        ('ЛР2, перегрузка E1',{'u_e1':10},{'R3':200}),
        ('ЛР2, перегрузка E2',{}, {'R4':200}),
        ('ЛР2, обе перегрузки',{'u_e1':10,'pol':1},{'R3':200,'R4':500}),
        ('ЛР2, пределы 3 и 4 мА',{'i_e1':'3m','i_e2':'4m'},{'R3':100,'R4':500}),
        ('ЛР1, 10 В',{'lab':1},{}),
        ('ЛР1, предел E2',{'lab':1,'u_e2':30},{}),
        ('ЛР5, 15 В',{'lab':5,'u_e2':15},{}),
        ('ЛР5, перегрузка E2',{'lab':5,'u_e2':25},{'R2':500}),
        ('ЛР1, JP1 разомкнута',{'lab':1},{'RJP1':'1T'}),
        ('ЛР5, JP2 разомкнута',{'lab':5},{'RJP2':'1T'}),
    ]
    rows=[]
    for title,params,loads in tests:
        values,_,_=validate(title,params,loads)
        print(title,*(round(x,6) for x in values))
        inputs=' '.join(f'{k}={z}' for k,z in {**params,**loads}.items()) or 'по умолчанию'
        rows.append([title,inputs,*[f'{x:.7f}' for x in values],'OK'])
    with (out/'results.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp,delimiter=';')
        w.writerow(['Режим','Изменения','V1, В','Uзи, В','E2, В','V2, В','A1, мА','A2, мА','Проверка'])
        w.writerows(rows)
    print(f'OK: {len(rows)}')
def sweep():
    count=0
    worst_u=worst_i=0.
    for u in [0,.5,1,2.4,6,9,10,12,24,25]:
        for lab in [1,2,5]:
            for r in [.001,1,100,500,1000,5000,1e6,1e12]:
                _,du,di=validate((lab,u,r),dict(lab=lab,u_e1=u,u_e2=u),
                                 {'R3':r,'R4' if lab==2 else 'R2':r})
                worst_u,worst_i=max(du,worst_u),max(di,worst_i)
                count+=1
    return f'{count} DC cases OK. Max |dU| = {worst_u:.5g} V, max |dI| = {worst_i:.5g} A.'

if __name__=='__main__':
    run()
    result=sweep()
    print(result)
    (out/'sweep.txt').write_text(result+'\n',encoding='utf8')

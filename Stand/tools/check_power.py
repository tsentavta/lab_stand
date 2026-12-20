"""Проверка цепей Power.kicad_sch и расчёт вторичных цепей из XML KiCad."""
import csv
from itertools import product
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import check

OUT=check.ROOT/'Power'

def export():
    for args in [['erc','--exit-code-violations','-o','erc.rpt'],
                 ['export','netlist','--format','kicadxml','-o','Power.xml'],
                 ['export','pdf','--no-background-color','--exclude-pdf-property-popups','-o','Power.pdf']]:
        subprocess.run([check.cli,'sch',*args,'Power.kicad_sch'],cwd=OUT,check=True)

if '--export-power' in sys.argv:export()
xml=ET.parse(OUT/'Power.xml')
values={item.get('ref'):item.findtext('value') for item in xml.findall('components/comp')}
net={key:{} for key in values}
for signal in xml.findall('nets/net'):
    name=signal.get('name').lstrip('/')
    for node in signal.findall('node'):
        ref=node.get('ref')
        pin=int(node.get('pin'))
        assert pin not in net[ref]
        net[ref][pin]=None if name.startswith('unconnected-') else name

def topology():
    with (OUT/'Parts.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.reader(f,delimiter=';'))[1:]
        assert {k:v for k,v,_ in rows}==values and len(rows)==len(values)
    # Сопоставление контактов с независимым описанием узлов. Имена внутренних
    # цепей определяет KiCad, поэтому проверяем также отсутствие слияния узлов.
    actual={}
    checked=set()
    def pin(ref,*keys,nums=None):
        checked.add(ref)
        nums=nums or range(1,len(keys)+1)
        assert set(net[ref])==set(nums),ref
        for pad,key in zip(nums,keys):
            v=net[ref][pad]
            if key is None:
                assert v is None,(ref,pad)
                continue
            if key.startswith('_'):actual.setdefault(key,v)
            else:actual[key]=key
            assert v and actual[key]==v,(ref,pad,key,v)
    pin('J1','VIN','P0')
    pin('Q1','P0','P5','VIN')
    pin('J4','_range','E2_N')
    for j in ('1','2'):
        h,l,ref,reg,fb,pos,neg='H'+j,'L'+j,'REF'+j,'REG'+j,'FB'+j,'E'+j+'_P','E'+j+'_N'
        mid,inp,cs,trim,iset,low,wipe,amp,vset,dk,off=['_'+s+j for s in
           ['mid','in','cs','trim','iset','low','wipe','amp','vset','dk','off']]
        pin('F'+j,'P5',inp)
        pin('PS'+j,'P0',inp,h,mid,l,nums=[1,2,4,5,6])
        pin('J'+str(int(j)+1),pos,neg)
        pin('U'+j+'01',ref,neg,None)
        pin('U'+j+'02',neg,l,None)
        pin('U'+j+'03',iset,cs,h)
        pin('U'+j+'04',None,fb,vset,l,None,amp,h,None)
        pin('SW'+j+'01',reg,pos,off)
        pin('JP'+j+'01',low,reg)
        pin('RV'+j+'01',trim,reg,reg)
        pin('RV'+j+'02',neg,wipe,ref)
        pin('D'+j+'01',dk,reg)
        pin('D'+j+'02',pos,neg)
        for k,row in enumerate([(inp,'P0'),(inp,'P0'),(h,mid),(mid,l),(ref,neg),(neg,l),
                                (h,l),(vset,neg),(fb,amp),(h,l),(reg,neg)],1):
            pin(f'C{j}{k:02}',*row)
        for k,row in enumerate([(h,ref),(cs,reg),(iset,trim),(iset,low),(wipe,neg),(wipe,vset),
                                (neg,fb),(fb,reg),(fb,'_range'),(fb,'_range'),(amp,dk),(off,neg)],1):
            if k in (9,10) and j=='1':continue
            pin(f'R{j}{k:02}',*row)
    assert set(net)==checked
    assert len(set(actual.values()))==len(actual)
    groups=[]
    def union(pins):
        g=set(pins)-{None}
        for seen in groups[:]:
            if seen & g:
                g.update(seen)
                groups.remove(seen)
        groups.append(g)
    for k,pads in net.items():
        if k.startswith('PS'):
            union([pads[1],pads[2]])
            union([pads[4],pads[5],pads[6]])
        else:union(pads.values())
    assert len(groups)==3
    for g in groups:
        assert len(g & {'P0','E1_N','E2_N'})==1
    summary=f'XML KiCad. Проверено компонентов — {len(net)}, выводов — {sum(map(len,net.values()))}. Три раздельные группы цепей на схеме питания.'
    print(summary)
    (OUT/'connectivity.txt').write_text(summary+'\n'+'\n'.join(' '.join(sorted(g)) for g in groups)+'\n','utf8')

def number(ref):
    s=values[ref].split()[0]
    m=re.fullmatch(r'(\d+)([RkMnupr])(\d*)',s)
    scale={'R':1,'k':1e3,'M':1e6,'n':1e-9,'u':1e-6,'p':1e-12}
    return float(m[1]+'.'+m[3])*scale[m[2]]

def node(ref,pin):
    return re.sub('[^a-zA-Z0-9_]','_',net[ref][pin]).lower()

def channel(j,x,load=1e12,raw=30,high=False,low=False,enabled=True,cal=2277.1,bench=False):
    """Формирует модель постоянного тока из контактов и номиналов XML."""
    assert j in (1,2) and 0<=x<=1 and not (j==1 and high)
    assert 0<=cal<=5000 and load>0
    def key(prefix,n):return f'{prefix}{j}{n:02}'
    def p(prefix,k,pad):return node(key(prefix,k),pad)
    def row(prefix,k):return [p(prefix,k,n) for n in (1,2)]
    def val(prefix,k):return number(key(prefix,k))
    def r(k):return val('R',k)
    h,mid,l=[node('PS'+str(j),k) for k in (4,5,6)]
    pos,neg=[node('J'+str(j+1),k) for k in (1,2)]
    out=[f'* Secondary E{j}. Floating supply with a numerical DC reference.',
         f'Vh{j} {h} {mid} {raw/2}',f'Vl{j} {mid} {l} {raw/2}',
         f'Rref{j} {l} 0 {"100G" if bench and bench["lab"]==2 and j==1 else "1Meg"}']
    for k in range(1,13):
        if key('R',k) in values:
            out.append(f'{key("R",k)} {" ".join(row("R",k))} {r(k):.9g}')
    for k in range(3,12):
        out.append(f'{key("C",k)} {" ".join(row("C",k))} {val("C",k):.9g}')
    for k in [1,2]:
        cath,an=row('D',k)
        # Кусочно-линейная модель не даёт экспоненте переполняться при старте
        # решателя с полностью открытым шунтом и ненагруженным выходом.
        out.append(f'{key("BD",k)} {an} {cath} I=max(0,(v({an},{cath})-.7)/5)')
    for k,v in [(1,2.50),(2,2.048)]:
        out.append(f'Vz{j}{k} {" ".join(row("U",k))} {v}')
    # ISET из IN. Буфер OUT повторяет потенциал SET, получая ток от того же IN.
    u=lambda k,t:p('U',k,t)
    out.extend([f'Iset{j} {u(3,3)} {u(3,1)} 10u',
                f'Ecs{j} {u(3,2)} {u(3,3)} {u(3,1)} {u(3,3)} 1',
                f'Rcal{j} {" ".join(row("RV",1))} {max(.0001,cal)}',
                f'Rlow{j} {" ".join(row("JP",1))} {"1m" if low else "1T"}'])
    pot=val('RV',2)
    a,w,b=[p('RV',2,n) for n in [1,2,3]]
    out.extend([f'Rpot{j}a {a} {w} {max(.001,pot*x)}',
                f'Rpot{j}b {w} {b} {max(.001,pot*(1-x))}'])
    if j==2:
        out.append(f'Rrange {node("J4",1)} {node("J4",2)} {"1m" if high else "1T"}')
    # Верхнее насыщение при ограничении тока. Нижний запас проверяем
    # по найденной рабочей точке, чтобы не скрыть выход за границу модели.
    out.extend([f'Bamp{j} oa{j} {u(4,4)} V=min({raw-.2},1e6*v({u(4,3)},{u(4,2)}))',
                f'Ro{j} oa{j} {u(4,6)} 10',f'Iq{j} {u(4,7)} {u(4,4)} 1m'])
    for k in (1,3):
        closed=(k==1)==enabled
        out.append(f'Rsw{j}{k} {p("SW",1,2)} {p("SW",1,k)} {"10m" if closed else "1T"}')
    if bench:
        for port in (pos,neg):out.append(f'Rwire{port} {port} /{port.upper()} 1m')
    else:out.append(f'Rload{j} {pos} {neg} {load:.12g}')
    return '\n'.join(out)

def deck(a,b,bench=None):
    if bench:
        common=check.variant(**bench)
        common='\n'.join(s for s in common.splitlines() if not s.startswith(('XE1 ','XE2 ','.end')))
    else:common='Power DC from KiCad XML\n.temp 25\n.op'
    return '\n'.join([common,'.options itl1=500 reltol=1e-6 abstol=1e-12 vntol=1e-8',
        channel(1,**a,bench=bench),
        channel(2,**b,bench=bench),'.end',''])

def run_dc(a,b,bench=None):
    return check.solve(deck(a,b,bench))

def current(low=False,cal=2277.1):
    r=22100+cal
    if low:r=r*6190/(r+6190)
    return 1e-5*(1+r/24.9)

def inspect_point(v,j,opt,limits):
    """Отдельный аналитический расчёт для пассивной нагрузки, без моделей ОУ и диодов."""
    high=opt.get('high',False)
    rload=opt.get('load',1e12)
    enabled=opt.get('enabled',True)
    iset=current(opt.get('low',False),opt.get('cal',2277.1))
    x=opt['x']
    target=x*2.5*(10 if high else 4)/(1+10000*x*(1-x)/2200000)
    rfb=300000+100000/(3 if high else 1)
    predicted=min(target,iset/(1/rfb+(1/(rload+.01) if enabled else 0)))
    expected=predicted*rload/(rload+.01) if enabled else 0.
    minus=v[f'e{j}_n']
    measured=v[f'e{j}_p']-minus
    ureg=v[f'reg{j}']-minus
    load_ma=1000*measured/rload
    high_rail=v['h'+str(j)]
    low_rail=v['l'+str(j)]
    ltout=v[node(f'U{j}03',2)]
    drop=high_rail-ltout
    op=v[node(f'U{j}04',6)]-low_rail
    shunt=1000*v[f'bamp{j}#branch']
    bias=v[f'vz{j}1#branch']*1000
    lift=v[f'vz{j}2#branch']*1000
    draw=-1000*v[f'vh{j}#branch']
    ilt=1000*(ltout-v[f'reg{j}'])/24.9+.01
    err=abs(expected-measured)
    # У нулевой уставки даже микровольты ошибки, делённые на 1 мОм,
    # не характеризуют ток КЗ. Его проверяем только при ненулевой уставке.
    assert err<.0005 and abs(predicted-ureg)<.0005,(j,opt,expected,measured,ureg)
    assert abs(ilt-1000*iset)<.0002,(j,opt,ilt,iset)
    assert abs(ilt-load_ma-1000*ureg/rfb-shunt)<.0002,(j,opt,ilt,shunt,load_ma)
    if x and enabled:
        assert -.0001<=load_ma<1000*iset+.0002,(j,opt,load_ma)
        if rload==.001:assert abs(load_ma-1000*iset)<.001
    assert min(lift,bias)>.1 and max(lift,bias)<15,(j,opt,lift,bias)
    assert drop>=1.45 and op>.2 and op<=high_rail-low_rail and 0<draw<33,(j,opt,drop,op,draw)
    plt=drop*ilt
    pamp=op*shunt+(high_rail-low_rail)*1.
    row=[f'E{j}',high_rail-low_rail,25 if high else 10,x,'ON' if enabled else 'OFF',
        'LOW' if opt.get('low') else 'CAL',1000*iset,rload if rload<1e10 else 'ХХ',measured,load_ma,
        shunt,1000*ureg/rfb,bias,lift,drop,op,draw,plt,pamp,err*1000]
    limits.append(row)

def write_table(name,header,rows):
    def ru(s):
        return f'{s:.7f}'.replace('.',',') if isinstance(s,float) else str(s)
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(header.split('|'))
        writer.writerows([ru(c) for c in r] for r in rows)

def test_resistors():
    rows=[]
    loads=[1e12,5000.,2700.,1000.,200.,100.,.001]
    cases=0
    for raw,high,low,cal in product((29.3,30.,30.7),(False,True),(False,True),(2277.1,2775.1)):
        for i,x in enumerate((0.,.1,.5,1.)):
            for k,z in enumerate(loads):
                a=dict(x=x,raw=raw,low=low,load=z,cal=cal)
                # Одновременная работа с разными нагрузками и уставками.
                b=dict(x=(1.,.5,.1,0.)[i],raw=raw,low=not low,load=loads[-1-k],high=high,cal=cal)
                v=run_dc(a,b)
                for j,opt in enumerate([a,b],1):inspect_point(v,j,opt,rows)
                cases+=1
    for ena,enb in [(False,False),(False,True),(True,False)]:
        for z in [1e12,100.]:
            a=dict(x=1.,enabled=ena,load=z)
            b=dict(x=1.,enabled=enb,load=z,high=True)
            v=run_dc(a,b)
            for j,opt in enumerate([a,b],1):inspect_point(v,j,opt,rows)
            cases+=1
    write_table('DC.csv','Канал|H−L, В|Диапазон, В|Доля хода|Выход|Предел|Ток LT, мА|Нагрузка, Ом|U вых, В|I нагрузки, мА|I шунта ОУ, мА|I делителя, мА|I опоры 2,5 В, мА|I опоры 2,048 В, мА|U IN−OUT LT, В|U ОУ от L, В|I DC/DC, мА|P LT, мВт|P ОУ, мВт|Расхождение U, мВ',rows)
    def col(k):return [r[k] for r in rows]
    return [f'ngspice, .op, 25 °C. Две вторичные цепи по Power.xml. Совместных режимов — {cases}, строк — {len(rows)}.',
            f'Расхождение U с аналитическим расчётом до {max(col(19)):.5f} мВ при допуске 0,5 мВ.',
            f'Ток LT3092 при CAL 2277,1 Ом — {1000*current():.5f} мА, LOW — {1000*current(True):.5f} мА.',
            f'Ток LT3092 при CAL 2775,1 Ом — {1000*current(cal=2775.1):.5f} мА, LOW — {1000*current(True,2775.1):.5f} мА.',
            f'Ток опоры 2,500 В от {min(col(12)):.4f} до {max(col(12)):.4f} мА.',
            f'Ток опоры 2,048 В от {min(col(13)):.4f} до {max(col(13)):.4f} мА.',
            f'Минимум IN−OUT LT3092 {min(col(14)):.4f} В. Минимум OUT ОУ от L {min(col(15)):.4f} В.',
            f'Максимум тока DC/DC {max(col(16)):.3f} мА. Расчёт рассеяния до {max(col(17)):.1f} мВт на LT и {max(col(18)):.1f} мВт на ОУ.']

def test_stand():
    # Только прямые режимы матрицы. Положительное смещение на КП303 не подаём.
    cases=[('Д223',dict(lab=1,dut=1),0.,1.),
           ('Д9Б',dict(lab=1,dut=2),0.,1.),
           ('Д814Д, прямое',dict(lab=1,dut=3),0.,1.),
           ('Д814Д, обратное',dict(lab=1,dut=4),0.,1.),
           ('КП303',dict(lab=2,pol=-1,fet=1),.1,1.),
           ('R3, R4',dict(lab=2,pol=1,fet=0),.2,1.),
           ('КР198НТ1А, 5.1',dict(lab=5,bjt=1),0.,.16),
           ('КР198НТ1А, 5.1',dict(lab=5,bjt=1),0.,1.)]
    rows=[]
    for title,params,x,y in cases:
        fet=params['lab']==2
        for cal in [2277.1,2775.1]:
            a=dict(x=x,enabled=fet,cal=cal)
            b=dict(x=y,high=not fet,cal=cal)
            d=deck(a,b,params)
            assert not re.search('^XE[12] ',d,re.M)
            v=check.solve(d)
            e2=v['e2_p']-v['e2_n']
            v1,v2,i1,i2=[v[k] for k in ['xv1.read','xv2.read','xa1.read','xa2.read']]
            gs=v['/gate']-v['/source'] if fet else ''
            limit=current(cal=cal)*1000
            # Ветка вольтметра V2 смещена от 5 В. В режиме токоограничения
            # ток образца уменьшается на потребление обоих делителей.
            feed=1000*(v['reg2']-v['e2_n'])/(400000 if fet else 1e6/3)
            meter=.0009*v2-.0005
            shunt=1000*v['bamp2#branch']
            assert abs(limit-feed-meter-shunt-i1-i2)<.0002,(title,limit,feed,meter,shunt,i1,i2)
            if fet:
                assert 9.999<e2<10.001 and abs(i2)<1e-5
                assert abs(gs-params['pol']*v1)<1e-5
                # До V2 два провода и два контакта S2 по 1 мОм.
                assert abs(e2-v2-(i1+meter)*4e-6)<1e-6
                assert abs(i1-(2.125 if params['fet'] else 4.999))<.002
            else:
                assert abs(i1)<1e-5 and abs(e2-v2-(i2+meter))<.001
                if y==1.:
                    assert abs(shunt)<.0002 and limit-.09<i2<limit
                else:assert abs(i2-3.284)<.002
            assert v['h2']-v[node('U203',2)]>=1.45
            rows.append([params['lab'],title,limit,x,y,v1,gs,e2,v2,i1,i2,feed,meter,shunt])
    write_table('Bench.csv','Работа|Образец|Ток LT, мА|Доля E1|Доля E2|V1, В|Uзи, В|E2, В|V2, В|A1, мА|A2, мА|I делителя E2, мА|I V2, мА|I шунта ОУ E2, мА',rows)
    return [f'Стенд с тремя вставками. Проверено рабочих точек — {len(rows)}. Для E2 проверен баланс токов.',
            'Д814Д в обратном включении, максимум E2. Ток A2 при настройках LT3092 на 9,8 и 10 мА соответственно — '
            + ' и '.join(f'{r[10]:.5f}' for r in rows if r[1]=='Д814Д, обратное')+' мА.',
            'Только статическая модель. Преобразователи идеализированы, допуски, пуск, устойчивость и температура не проверены.']

def main():
    if not __debug__:raise SystemExit('Запустите Python без -O для проверки assert.')
    topology()
    result=test_resistors()+test_stand()
    example=deck(dict(x=1.,load=2000),dict(x=1.,high=True,load=2700))
    check.solve(example)
    (OUT/'Power_DC.cir').write_text(example,'ascii')
    text='\n'.join(result)+'\n'
    text=re.sub(r'(?<=\d)\.(?=\d)',',',text)
    (OUT/'validation.txt').write_text(text,'utf8')
    print(text)
if __name__=='__main__':main()




"""Лабораторная работа 2. Расчёт .op полной схемы для каждой пары уставок."""
from dataclasses import dataclass
import csv
import sys
import math
import xml.etree.ElementTree as ET
from check import ROOT,netlist,solve,variant
from digital import Meters,CHANNELS
import fet_link

OUT=ROOT/'FET'/'Results'
NAMES={1:'КП303',2:'КП305',3:'2N7000'}
TYPES={1:'Управляющий p–n-переход',2:'Встроенный n-канал',3:'Индуцированный n-канал'}
DRAINS=(0,.5,1,2,4,6,8,10)

@dataclass(frozen=True)
class Point:
    fet:int
    g:float
    d:float
    ug:float
    ud:float
    i:float
    v2:float
    e2:float
    digital:object
    @property
    def limited(self):return self.e2<self.d-.0001

def connections():
    xml=ET.parse(ROOT/'checks'/'Stand.xml')
    nets={n.get('name'):{(m.get('ref'),m.get('pin')) for m in n.findall('node')}
          for n in xml.findall('nets/net')}
    for key,pins in {'/GATE':{('A4','1'),('S1','3'),('X1','1')},
                     '/DRAIN':{('A4','2'),('A1','2'),('X2','1')},
                     '/SOURCE':{('A4','3'),('S1','4'),('S2','5'),('S3','5'),('X3','1')},
                     '/F_P':{('A1','1'),('S2','3'),('S3','3')}}.items():
        if nets[key]!=pins:raise ValueError((key,nets[key]))
    for line in ['XA4 /GATE /DRAIN /SOURCE FET_BOARD','XA1 /F_P /DRAIN IMETER',
                 'XS1 /E1_P /E1_N /GATE /SOURCE POLAR',
                 'XS2 /E2_P /E2_N /F_P /D_P /SOURCE /D_N SELECT2',
                 'XS3 /V2_P /V2_N /F_P /D_P /SOURCE /SENSE SELECT2']:
        if line not in netlist.splitlines():raise ValueError(line)
    if (fet_link.folder/'fet.lib').read_text('utf8')!=fet_link.library():
        raise ValueError('Пересоберите библиотеку FET командой python -B tools/check.py --export')

def point(f,g,d,limit=10,adc=None):
    if (f not in NAMES or not -10<=g<=10 or not 0<=d<=10 or not .01<=limit<=10
        or (f==1 and g>0) or (f==3 and g<0)):
        raise ValueError((f,g,d,limit))
    pol=-1 if g<0 or f==1 else 1
    v=solve(variant(lab=2,dut=0,fet=f,pol=pol,u_e1=f'{abs(g):.9f}',u_e2=f'{d:.9f}',
                    i_e1='10m',i_e2=f'{limit}m'))
    digital=(adc or Meters()).sample(2,pol,[v['x'+k.lower()+'.read'] for k in CHANNELS])
    ug=v[f'xa4.g{f}']-v['/source']
    ud=v[f'xa4.d{f}']-v['/source']
    i=v['xa1.read']
    v2=v['xv2.read']
    # Сравниваем узел выбранного стока после SA1 и показание V2 до A1.
    err=v2-ud-i*(.5+.01)/1000
    if (not all(map(math.isfinite,(ug,ud,i,v2))) or abs(ug-g)>1e-6 or
        abs(err)>1e-6 or abs(v['xa2.read'])>1e-6 or not -.00001<=i<=limit+.00001
        or not -.00001<=ud<=d+.0001):
        raise AssertionError((f,g,d,limit,ug,ud,i,err,v['xa2.read']))
    return Point(f,g,d,ug,ud,i,v2,v['/e2_p']-v['/e2_n'],digital)

def boundary(f,low,high,condition):
    # Поиск соседних уставок в мкВ по результатам расчёта всей цепи.
    a,b=round(low*1e6),round(high*1e6)
    def test(n):return condition(point(f,n/1e6,10))
    if test(a) or not test(b):raise ValueError((f,low,high))
    while b-a>1:
        m=(a+b)//2
        if test(m):b=m
        else:a=m
    return a/1e6,b/1e6

@dataclass
class Study:
    f:int
    threshold:float
    maximum:float
    gates:list
    fixed:list
    transfer:list
    output:list
    @property
    def t(self):
        return [[next(p for p in group if p.g==x) for x in self.gates] for group in self.transfer]
    @property
    def o(self):
        return [[next(p for p in group if p.d==x) for x in DRAINS] for group in self.output]
    @property
    def ref(self):return self.fixed.index(0) if self.f!=3 else 1
    @property
    def table(self):return 2*self.f-1

def study(f):
    connections()
    below,above=boundary(f,-6 if f!=3 else 0,0 if f!=3 else 3,lambda p:p.digital.values[2]>0)
    threshold=above if f==3 else below
    if f==1:
        lo,hi=threshold,0
        gates=[lo*k/5 for k in [4,3,2,1,0]]
        fixed=[0,lo/5,lo*2/5]
    elif f==2:
        lo,hi=threshold,-threshold
        gates=[hi*k/4 for k in range(-3,5)]
        fixed=[-hi/4,0,hi/4]
    else:
        lo=threshold
        # Последний шаг, при котором E2 сохраняет напряжение под нагрузкой.
        hi,_=boundary(f,lo,3,lambda p:p.limited)
        gates=[lo+k*(hi-lo)/5 for k in range(1,6)]
        fixed=[(lo+hi)/2,hi]
    gates=[round(x,6) for x in gates]
    fixed=[round(x,6) for x in fixed]
    grid=sorted(set(gates+[round(lo+(hi-lo)*k/100,6) for k in range(101)]))
    transfer=[]
    for d in (5,10):
        adc=Meters()
        transfer.append([point(f,g,d,adc=adc) for g in grid])
    # Для малого Uси берём шаг 10 мВ, чтобы показать переход к насыщению.
    output=[]
    drain_grid=sorted(set(DRAINS)|{k/100 for k in range(51)}|{k/20 for k in range(11,201)})
    for g in fixed:
        adc=Meters()
        output.append([point(f,g,d,adc=adc) for d in drain_grid])
    for group in transfer+output:
        if any(p.limited for p in group):raise AssertionError(('Ограничение E2',f,group[-1]))
        if any(b.i<a.i-1e-6 for a,b in zip(group,group[1:])):raise AssertionError('Проверить монотонность')
    return Study(f,threshold,hi,gates,fixed,transfer,output)

def slopes(group,axis):
    return [(b.i-a.i)/(getattr(b,axis)-getattr(a,axis)) for a,b in zip(group,group[1:])]+[None]

def parameters(s):
    t=s.t[1]
    o=s.o[s.ref]
    return slopes(t,'ug'),[p.i/p.ud if p.d else None for p in o],slopes(o,'ud')

def tables(s):
    y21,gout,y22=parameters(s)
    transfer=[['Uзи, В',*s.gates],['Iс при E2 = 5 В, мА',*[p.i for p in s.t[0]]],
              ['Iс при E2 = 10 В, мА',*[p.i for p in s.t[1]]],['y21, мСм',*y21]]
    output=[['E2, В',*DRAINS]]
    for k,group in enumerate(s.o):
        label=f'{s.fixed[k]:+.4f}'.replace('.',',') if s.fixed[k] else '0'
        output.append([f'Iс при Uзи = {label} В, мА',*[p.i for p in group]])
        if k==s.ref:
            output.extend([['Uси, В',*[p.ud for p in group]],['Gвых, мСм',*gout],['y22, мСм',*y22]])
    return transfer,output

def records(s):
    y21,gout,y22=parameters(s)
    for k,groups in enumerate((s.transfer,s.output)):
        for j,group in enumerate(groups):
            for p in group:
                tbl,stat,a,b='',None,None,None
                if k==0 and p.g in s.gates:
                    tbl=f'2.{s.table}'
                    if j==1:a=y21[s.gates.index(p.g)]
                if k==1 and p.d in DRAINS:
                    tbl=f'2.{s.table+1}'
                    if j==s.ref:
                        n=DRAINS.index(p.d)
                        stat,b=gout[n],y22[n]
                yield [NAMES[s.f],('Выходная' if k else 'Передаточная'),j+1,tbl,p.g,p.d,p.e2,
                       p.ug,p.ud,p.i,p.v2,stat,a,b,p.digital.gate,p.digital.device,p.digital.values[2],
                       *p.digital.ranges[:3]]

def write_csv(name,header,rows):
    def ru(x):
        if x is None:return ''
        if isinstance(x,str):return x
        if abs(x)<5e-10:x=0
        return f'{x:.9f}'.rstrip('0').rstrip('.').replace('.',',')
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp,delimiter=';')
        w.writerow([ru(x) for x in header])
        w.writerows([[ru(x) for x in row] for row in rows])

def export(all_studies):
    OUT.mkdir(exist_ok=True)
    data=[row for s in all_studies for row in records(s)]
    header=['Образец','Семейство','Кривая','Таблица','Уставка Uзи, В','Уставка E2, В','Выход E2, В',
            'Uзи, В','Uси, В','Iс (A1), мА','V2, В','Gвых, мСм','y21, мСм','y22, мСм',
            'Панель Uзи, В','Панель Uси, В','Панель A1, мА','Диапазон V1, В','Диапазон V2, В','Диапазон A1, мА']
    write_csv('curves.csv',header,data)
    write_csv('tables.csv',header,[row for row in data if row[3]])
    for s in all_studies:
        for i,table in enumerate(tables(s)):
            write_csv(f'table_2_{s.table+i}.csv',table[0],table[1:])
    summary=[]
    for s in all_studies:
        for name,g in [('Отсечка' if s.f!=3 else 'Начало проводимости',s.threshold),
                       ('Нулевое смещение',0),('Верхняя граница',s.maximum)]:
            if s.f==1 and name=='Верхняя граница':continue
            p=point(s.f,g,10)
            summary.append([NAMES[s.f],name,g,p.ud,p.i,p.digital.values[2]])
    write_csv('bounds.csv',['Образец','Режим при E2 = 10 В','Уставка Uзи, В','Uси, В','Iс, мА','A1 цифровой, мА'],summary)
    print('Curves:',len(data),'Table points:',sum(bool(r[3]) for r in data))
    for row in summary:print(*row)

if __name__=='__main__':
    data=[study(f) for f in NAMES]
    export(data)
    if '--data-only' not in sys.argv:
        from report_fet import report
        report(data)


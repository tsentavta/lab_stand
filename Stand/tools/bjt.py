"""Лабораторная работа 5. Рабочие точки всей схемы Stand с матрицей A5."""
from dataclasses import dataclass
import csv
import math
import sys
import bjt_link
import coupling
from check import ROOT,netlist,solve,variant
from digital import Meters,CHANNELS

OUT=ROOT/'BJT'/'Results'
TITLES={1:'База и эмиттер замкнуты',2:'Коллектор разомкнут',3:'Эмиттер разомкнут',
        4:'Эмиттер и коллектор замкнуты',5:'База и коллектор замкнуты'}
SHORT={1:'Б–Э замкнуты',2:'К разомкнут',3:'Э разомкнут',4:'Э–К замкнуты',5:'Б–К замкнуты'}
PINS={1:'7',2:'5',3:'4',4:'1+2',5:'12'}
VT={1:1,2:2,3:2,4:3,5:4}
CODES=(1,2,3,4,5,-2,-4,-5)
NAMES={k:f'5.{abs(k)}  {SHORT[abs(k)]}'+(' • обр.' if k<0 else '') for k in CODES}
DIRECT=(10,6,3,1,.5,0)
REVERSE=(-10,-6,-2,-.5,0)

@dataclass
class Point:
    dut:int
    setting:float
    e2:float
    u:float
    i:float
    v2:float
    a2:float
    digital_u:float
    digital_i:float
    vrange:int
    irange:int
    goal:float=None
    @property
    def limited(self):return self.setting-self.e2>.0001
    @property
    def power(self):return self.u*self.i
    @property
    def R(self):
        # При нулевой уставке и ниже разрешения А2 отношение U/I неинформативно.
        return 1000*self.u/self.i if self.setting and abs(self.i)>=.000078125 else None
    @property
    def flags(self):
        return ', '.join(t for test,t in [(self.u < -5,'Uэб > 5 В'),(self.power>20,'P > 20 мВт')] if test)

def connections():
    pins=bjt_link.nets(ROOT/'checks'/'Stand.xml')
    groups={'ANOD':'A3.1 A5.1 JP1.1 X11.1 X12.1 X13.1','KAT':'A2.1 A3.2 A5.2 X10.1',
            'SENSE':'A2.2 R1.1 S3.6 X15.1 X16.1','R_RET':'JP2.1 R1.2 X17.1 X18.1 X19.1',
            'D_P':'JP1.2 S2.4 S3.4 X14.1','D_N':'JP2.2 S2.6 X20.1'}
    for node,group in groups.items():
        if pins[node]!={tuple(p.split('.')) for p in group.split()}:raise ValueError((node,pins[node]))
    for line in ['XA5 /ANOD /KAT BJT_BOARD','XA2 /KAT /SENSE IMETER','R1 /SENSE /R_RET 1k',
                 'RJP1 /ANOD /D_P 1m','RJP2 /R_RET /D_N 1m']:
        if line not in netlist.splitlines():raise ValueError(line)
    for link,filename in [(bjt_link,'bjt.lib'),(coupling,'insert.lib')]:
        if (link.folder/filename).read_text('utf8')!=link.library():
            raise ValueError(f'Обновите {filename} командой python -B tools/check.py --export')

def voltage(v,d):
    pin=PINS[abs(d)].replace('+','_')
    return v['xa5.bus']-v['xa5.p'+pin]

def point(d,setting,adc=None,limit=10):
    if d not in CODES or not 0<=setting<=25 or not .01<=limit<=10:raise ValueError((d,setting,limit))
    v=solve(variant(lab=5,bjt=abs(d),rev5=int(d<0),u_e1=0,u_e2=f'{setting:.12f}',i_e2=f'{limit}m'))
    sample=(adc or Meters()).sample(5,-1,[v['x'+k.lower()+'.read'] for k in CHANNELS])
    sign=-1 if d<0 else 1
    e=v['/e2_p']-v['/e2_n']
    u=voltage(v,d)
    i=v['xa2.read']
    v2=v['xv2.read']
    # Ом × мА / 1000. Между V2 и DA1 стоят JP1, A2, XP1, XP2 и XP3.
    drop=v2-sign*u-i*.531/1000
    # Для R1 = 1 кОм численное значение падения в В равно току в мА.
    feed=v['/sense']-v['/r_ret']
    if (not all(map(math.isfinite,(u,i,e,feed,v2))) or abs(drop)>1e-6 or
        abs(feed-i-(.9*v2-.5)*.001)>1e-6 or abs(v['xa1.read'])>1e-6 or
        not -1e-6<=i<=limit+1e-6 or feed>limit+1e-6 or sign*u<0):
        raise AssertionError((d,setting,limit,e,u,i,feed,v2,drop))
    return Point(d,setting,e,u,sign*i,v2,i,sign*sample.device,
                 sign*sample.values[3],sample.ranges[1],sample.ranges[3])

def at_current(d,target):
    if target not in (DIRECT if d>0 else REVERSE):raise ValueError((d,target))
    if not target:p=point(d,0)
    elif abs(target)==10:
        # Из-за делителя V2 и резерва E2 заданные 10 мА недостижимы.
        high=point(d,25)
        p=point(d,math.ceil((high.e2+.0002)*100)/100)
        if not p.limited or abs(p.i-high.i)>1e-6:raise AssertionError((d,high,p))
    else:
        lo,hi=0.,25.
        for _ in range(32):
            mid=(lo+hi)/2
            p=point(d,mid)
            if p.a2<abs(target):lo=mid
            else:hi=mid
        if abs(p.i-target)>1e-6:raise AssertionError((d,target,p))
    p.goal=target
    return p

def curve(d,limit=10):
    adc=Meters()
    points=[]
    for j in range(1251):
        p=point(d,j/50,adc,limit)
        points.append(p)
        if p.limited:break
    return points

def write(path,rows):
    def ru(x):
        if x is None:return ''
        if isinstance(x,str):return x
        return f'{0 if abs(x)<.5e-9 else x:.9f}'.replace('.',',')
    with path.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp,delimiter=';')
        w.writerow(['Таблица','Включение','Транзистор','XP2','Ветвь','Задано I, мА','I, мА','U, В','R, Ом',
                    'P, мВт','За справочными пределами','Уставка E2, В','Выход E2, В','V2, В','A2, мА',
                    'U по АЦП, В','I по АЦП, мА','Предел V2, В','Предел A2, мА','Режим E2'])
        for p in rows:
            k=abs(p.dut)
            w.writerow([f'5.{k}',TITLES[k],f'VT{VT[k]}',PINS[k],'Прямая' if p.dut>0 else 'Обратная',
                        *map(ru,[p.goal,p.i,p.u,p.R,p.power,p.flags,p.setting,p.e2,p.v2,p.a2,p.digital_u,p.digital_i]),
                        p.vrange,p.irange,'Ограничение тока' if p.limited else 'Стабилизация напряжения'])

def run():
    connections()
    branches={}
    tables={}
    for d in CODES:
        group=curve(d)
        pts=[at_current(d,x) for x in (DIRECT if d>0 else REVERSE)]
        if d<0 and next(p for p in group if p.setting==5).digital_i!=0:
            raise AssertionError('Проверить вывод отчёта о показании A2 при E2 = 5 В')
        for a,b in zip(group,group[1:]):
            if b.a2<a.a2-1e-6 or abs(b.u)<abs(a.u)-1e-6:raise AssertionError(('монотонность',a,b))
        if not group[-1].limited or abs(group[-1].i-pts[0].i)>1e-6:raise AssertionError(group[-1])
        for p in group+pts:
            if abs(p.digital_u-p.u)>.0005 or abs(p.digital_i-p.i)>.00009:raise AssertionError(('АЦП',p))
        branches[d]=group
        tables[d]=pts
        print(NAMES[d],len(group),[(round(p.i,5),round(p.u,5)) for p in pts],flush=True)
    OUT.mkdir(exist_ok=True)
    points=[p for group in branches.values() for p in group]
    rows=[p for group in tables.values() for p in group]
    write(OUT/'curves.csv',points)
    write(OUT/'tables.csv',rows)
    for k in TITLES:write(OUT/f'table_5_{k}.csv',tables[k]+tables.get(-k,[]))
    result=(f'Рассчитано {len(points)} точек ВАХ и {len(rows)} строк таблиц 5.1–5.5.\n'
            f'Из них {sum(bool(p.flags) for p in rows)} строк таблиц превышают справочные пределы.\n'
            'Проверены списки соединений, монотонность, знак, баланс токов R1, A2 и V2,\n'
            'падение на шунте и контактах, работа ограничителя и цифровые отсчёты.\n')
    print(result)
    (OUT/'validation.txt').write_text(result,'utf8')
    return branches,tables

if __name__=='__main__':
    data=run()
    if '--data-only' not in sys.argv:
        from report_bjt import report
        report(*data)


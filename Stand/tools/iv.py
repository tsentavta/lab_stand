"""Лабораторная работа 1. Рабочие точки всей цепи, экспортированной из KiCad."""
from dataclasses import dataclass
from pathlib import Path
import math,csv
import xml.etree.ElementTree as ET
from check import ROOT,netlist,variant,solve
from digital import Meters,CHANNELS
import coupling

RESULT=ROOT/'IV'
NAMES={1:'Д223',2:'Д9Б',3:'Д814Д, прямо',4:'Д814Д, обратно'}
TYPES={1:'Кремниевый диод',2:'Германиевый диод',3:'Стабилитрон',4:'Стабилитрон'}
TARGETS=(0,.5,1,3,6,10)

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
    R:float=None
    r:float=None
    @property
    def limited(self):return self.setting-self.e2>0.0001

def connections():
    assert 'XA3 /ANOD /KAT INSERT' in netlist
    assert (coupling.folder/'insert.lib').read_text('utf8')==coupling.library()
    xml=ET.parse(coupling.folder/'Insert.xml')
    nodes={n.get('name').lstrip('/'):set((m.get('ref'),m.get('pin')) for m in n.findall('node'))
           for n in xml.findall('nets/net')}
    assert nodes=={'H':{('XP1','1'),('SA1','1')},'L':{('XP2','1'),('SA2','2'),('VD1','2'),('VD2','2')},
        'SI':{('SA1','2'),('VD1','1')},'GE':{('SA1','3'),('VD2','1')},
        'Z':{('SA1','4'),('SA2','1')},'ZA':{('SA2','3'),('VD3','1')},'ZK':{('SA2','4'),('VD3','2')}}

def voltage(v,d):
    if d in (1,2):return v['xa3.si' if d==1 else 'xa3.ge']-v['/kat']
    return v['xa3.za']-v['xa3.zk']

def point(d,setting,adc=None,limit=10):
    if d not in NAMES or not (0<=setting<=25 and 0<limit<=10):raise ValueError((d,setting,limit))
    v=solve(variant(lab=1,dut=d,u_e1=0,u_e2=f'{setting:.12f}',i_e2=f'{limit}m'))
    adc=adc or Meters()
    sample=adc.sample(1,-1,[v['x'+n.lower()+'.read'] for n in CHANNELS])
    sign=-1 if d==4 else 1
    e=v['/e2_p']-v['/e2_n']
    i=v['xa2.read']
    u=voltage(v,d)
    volt=v['xv2.read']
    # Сравнение независимых узлов, включая контакты SA1, SA2, JP1 и шунт A2.
    delta=volt-sign*u-i*.001*(.5+.001+(.01 if d<3 else .03))
    if abs(delta)>1e-6 or not -.00001<=i<=10.000001 or abs(v['xa1.read'])>1e-6:
        raise AssertionError((d,setting,delta,i,v['xa1.read']))
    # Баланс токов A2 и смещённого делителя V2 на последовательном резисторе.
    feed=(v['/sense']-v['/r_ret'])
    if feed>limit+.000001 or abs(feed-i-(.9*volt-.5)*.001)>1e-6:
        raise AssertionError((d,setting,'KCL',feed,i))
    return Point(d,setting,e,u,sign*i,volt,i,sign*sample.device,
                 sign*sample.values[3],sample.ranges[1],sample.ranges[3])

def at_current(d,target):
    # При нулевой уставке сохраняется расчётный остаток входного тока V2.
    if target==0:p=point(d,0)
    else:
        high=point(d,25)
        if high.a2<target:
            # Первая сотая вольта, гарантирующая режим ограничения тока.
            p=point(d,min(25,math.ceil((high.e2+.0002)*100)/100))
            assert abs(p.i-high.i)<1e-6 and p.limited and target==10
        else:
            lo,hi=0.,25.
            for _ in range(32):
                mid=(lo+hi)/2
                p=point(d,mid)
                if p.a2<target:lo=mid
                else:hi=mid
            if abs(p.a2-target)>1e-6:raise AssertionError((d,target,p))
    p.goal=-target if d==4 and target else target
    if target:p.R=1000*p.u/p.i
    return p

def curve(d,limit=10):
    adc=Meters()
    data=[]
    for j in range(1251):
        p=point(d,j/50,adc,limit)
        data.append(p)
        if p.limited:break
    return data

def table(d):
    rows=[at_current(d,x) for x in TARGETS]
    if d==4:rows.reverse()
    for a,b in zip(rows,rows[1:]):
        if a.goal and b.goal:
            a.r=1000*(b.u-a.u)/(b.i-a.i)
            assert a.r>0 and a.R>0
    return rows

def save(path,rows):
    def ru(x):
        if x is None:return ''
        return f'{x:.9f}'.replace('.',',')
    with path.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp,delimiter=';')
        w.writerow(['Таблица','Прибор','Задано I, мА','I диода, мА','U диода, В','R, Ом','r, Ом',
          'Уставка E2, В','Выход E2, В','V2, В','A2, мА','U по АЦП, В','I по АЦП, мА',
          'Предел V2, В','Предел A2, мА','Режим E2'])
        for p in rows:
            w.writerow([f'1.{p.dut+1}',NAMES[p.dut],
                *map(ru,[p.goal,p.i,p.u,p.R,p.r,p.setting,p.e2,p.v2,p.a2,p.digital_u,p.digital_i]),
                p.vrange,p.irange,'Ограничение тока' if p.limited else 'Стабилизация напряжения'])

def run():
    connections()
    RESULT.mkdir(exist_ok=True)
    branches={};tables={}
    for d in NAMES:
        sweep=curve(d)
        pts=table(d)
        assert sweep[-1].limited and abs(sweep[-1].i-pts[0 if d==4 else -1].i)<1e-6
        for a,b in zip(sweep,sweep[1:]):
            assert a.a2<=b.a2+1e-6 and abs(a.u)<=abs(b.u)+1e-6,(d,a,b)
        assert all(abs(p.digital_u-p.u)<.0012 and abs(p.digital_i-p.i)<.0001 for p in sweep)
        branches[d]=sweep
        tables[d]=pts
        print(NAMES[d],len(sweep),[(round(p.i,6),round(p.u,6)) for p in pts],flush=True)
    z=at_current(4,5)
    assert 11.5<=-z.u<=14
    save(RESULT/'curves.csv',[p for group in branches.values() for p in group])
    save(RESULT/'tables.csv',[p for group in tables.values() for p in group])
    summary=f'OK. {sum(map(len,branches.values()))} sweep points, 24 table rows. D814D at 5 mA: {abs(z.u):.6f} V.'
    (RESULT/'validation.txt').write_text(summary+'\n','utf8')
    print(summary)
    return branches,tables

if __name__=='__main__':
    data=run()
    if '--data-only' not in __import__('sys').argv:
        from report_iv import produce
        produce(*data)


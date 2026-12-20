"""Проверка цепей A5, режимов ограничителя и токов выводов матрицы."""
import math
import sys
from bjt import OUT,CODES,DIRECT,REVERSE,VT,connections,point,at_current
from check import solve,variant

connections()
for j in [1,3]:
    v=solve(variant(lab=5,bjt=j,rev5=1,u_e2=10))
    assert abs(v['xa2.read'])<1e-6 and 'xa5.bus' not in v
for d in CODES:
    # Независимый контроль через токи сопротивлений выводов C, B, E.
    v=solve(variant(lab=5,bjt=abs(d),rev5=int(d<0),u_e2=15 if d<0 else 7))
    lead=lambda k:v['xa5.'+k]
    def currents(j,c,b,e):
        return [1000*(lead(k)-lead(f'xda1.xvt{j}.{pin}i'))/r
                for k,pin,r in zip([c,b,e],'cbe',[4,8,.8])]
    devices=[('p7','bus','bus'),('p4','bus','p5'),('p1_2','bus','p1_2'),('bus','bus','p12')]
    for j,args in enumerate(devices,1):
        ic,ib,ie=currents(j,*args)
        assert abs(ic+ib+ie)<.00001,(d,j,ic,ib,ie)
        if j!=VT[abs(d)]:
            assert max(map(abs,[ic,ib,ie]))<.00001,(d,j,ic,ib,ie)
            continue
        if abs(d)==2:assert abs(ic)<1e-6
        if abs(d)==3:assert abs(ie)<1e-6
        incoming={1:ib+ie,2:ib,3:ib,4:ib,5:ic+ib}[abs(d)]
        assert abs(incoming-math.copysign(v['xa2.read'],d))<.00001,(d,incoming,v['xa2.read'])
    for goal in DIRECT if d>0 else REVERSE:
        p=at_current(d,goal)
        assert p.limited==(abs(goal)==10)
        assert abs(p.i-goal)<(.007 if p.limited else .000001)
        assert (p.R is None)==(goal==0)
        if goal:
            assert p.R>0 and abs(p.R*p.i/1000-p.u)<1e-10
        assert bool(p.flags)==(goal<0)
        assert (p.power>20)==(goal<=-6)
        if goal<0:
            # В обратной ветви напряжение определяется моделью Drev и суммой Rb, Re, Rs.
            calc=6.6+1.3*8.617333e-5*298.15*math.log(p.a2)+.0108*p.a2
            assert abs(calc+p.u)<.0002,(p,calc)
        if d==5 and goal:
            assert abs(p.u-(.02569*math.log(p.a2*.001/5e-15)))<.02
count=0
for d in CODES:
    for limit in [.01,.1,.5,1,3,6,9.99,10]:
        for u in [0,.5,1,4,5,6.6,7.1,10.8,16.79,18,25]:
            p=point(d,u,limit=limit)
            assert abs(p.i)<=limit+1e-6
            count+=1
    if '--full' in sys.argv:
        for j in range(2501):
            p=point(d,j/100)
            assert abs(p.i)<=10
            count+=1
summary=(f'Пройдено {count} проверок уставок напряжения и ограничителя для восьми ветвей.\n'
         'Проверены токи выводов четырёх транзисторов, разомкнутые электроды VT2,\n'
         'блокировка обратного включения 5.1 и 5.3, расчёт R и метки превышения пределов.\n')
print(summary)
if '--full' in sys.argv:
    OUT.mkdir(exist_ok=True)
    (OUT/'ranges.txt').write_text(summary+'Сетка E2 от 0 до 25 В с шагом 0,01 В и выборочные нагрузки.\n','utf8')


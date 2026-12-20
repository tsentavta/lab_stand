"""Проверки режима работы 2 на списках соединений обеих схем KiCad."""
from math import isclose
from check import solve,variant,netlist
from fet import OUT,point,study,parameters,records,NAMES,connections

connections()
v=solve(variant(lab=2,fet=1,pol=-1,u_e1=1,u_e2=10))
assert abs(v['xa1.read']-2.124)<.001 and abs(v['xa2.read'])<1e-6
v=solve(variant(lab=2,fet=1,pol=1,u_e1=5))
assert abs(v['/gate']-v['/source'])<1e-6
v=solve(variant(lab=2,fet=2,u_e2=25,u_e1=0))
assert abs(v['xv2.read']-10)<.0001

count=limited=0
for f,gates in [(1,[-10,-2.5,-1,0]),(2,[-10,-2,0,1,2,3,10]),(3,[0,1.95,2,2.38,2.39,3,10])]:
    for g in gates:
        for d in (0,.05,.5,1,5,10):
            for limit in (.01,.1,1,4,9.99,10):
                p=point(f,g,d,limit)
                count+=1
                limited+=int(p.limited)
                if p.limited:
                    # Вход V2 забирает (0,9 U − 0,5) мкА. Из резерва E2 вычтено 0,5 мкА.
                    assert abs(p.i+.0009*p.v2-limit)<.00002,(f,g,d,limit,p)
                assert abs(p.digital.device-p.ud)<.0004
                assert abs(p.digital.values[2]-p.i)<.00009
summary=[f'Проверено {count} режимов, включая {limited} с ограничением тока.',
         'Два состояния S1, блокировка положительного смещения КП303, предел 10 В для E2.',
         'Порядок контактов A4, SA1, X1–X3 и всех образцов проверен по KiCad.']
n=0
for f in NAMES:
    s=study(f)
    t,o=s.t,s.o
    assert len(t)==2 and len(o)==(2 if f==3 else 3)
    assert len(t[0])==(8 if f==2 else 5) and all(len(group)==8 for group in o)
    assert all(a.i<b.i for a,b in zip(*t))
    y,g,h=parameters(s)
    assert y[-1] is None and h[-1] is None and g[0] is None
    assert all(q>0 for q in y[:-1]+h[:-1]+g[1:])
    for j in range(len(t[1])-1):
        a,b=t[1][j:j+2]
        assert isclose(a.i+y[j]*(b.ug-a.ug),b.i)
    group=o[s.ref]
    for j in range(1,len(group)):
        a,b=group[j-1:j+1]
        assert isclose(g[j]*b.ud,b.i) and isclose(a.i+h[j-1]*(b.ud-a.ud),b.i)
    # Независимая сверка аналитической формулы насыщения для моделей NJF и NMOS Level 1.
    vto,k,lam={1:(-2.5,.8,.018),2:(-2,.5,.015),3:(1.95,45,.015)}[f]
    for p in t[0]+t[1]:
        assert p.ud>p.ug-vto
        pred=k*(p.ug-vto)**2*(1+lam*p.ud)
        assert abs(pred-p.i)<.00002,(p,pred)
    if f<3:
        assert point(f,s.threshold,10).digital.values[2]==0
        assert point(f,s.threshold+1e-6,10).digital.values[2]>0
    else:
        assert point(f,s.threshold-1e-6,10).digital.values[2]==0
        assert point(f,s.threshold,10).digital.values[2]>0
        assert point(f,s.maximum+1e-6,10).limited
        assert 9.99<group[-1].i<10
    rows=list(records(s))
    n+=sum(bool(row[3]) for row in rows)
    summary.append(f'{NAMES[f]}   {len(rows)} точек, таблицы 2.{s.table} и 2.{s.table+1}.')
assert n==100
summary.append('100 табличных точек. Проверены токи насыщения, границы проводимости, Gвых, y21, y22.')
print('\n'.join(summary))
OUT.mkdir(exist_ok=True)
(OUT/'validation.txt').write_text('\n'.join(summary)+'\n','utf8')


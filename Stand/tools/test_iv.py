"""Регулятор E2 с шагом панели и крайние случаи смены диапазонов."""
from iv import NAMES, point, connections, RESULT

connections()
n=0
for d in NAMES:
    for limit in [.01,.1,.5,1,3,6,9.99,10]:
        for u in [0,.5,1,4,10,12.66,13,16,24,25]:
            point(d,u,limit=limit)
            n+=1
    for j in range(2501):
        p=point(d,j/100)
        assert abs(p.i)<=10
        n+=1
summary=f'OK. {n} operating points. E2 = 0...25 V, 0.01 V steps at 10 mA and selected limits at 10 voltages.'
print(summary)
RESULT.mkdir(exist_ok=True)
(RESULT/'ranges.txt').write_text(summary+'\n','utf8')

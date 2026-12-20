"""Проверка коммутации по XML трёх проектов и расчёт собранных цепей в ngspice."""
import csv
from itertools import product
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import check
import check_power as ps

OUT=check.ROOT/'Switching'
if '--export-switching' in sys.argv:
    for args in [['erc','--exit-code-violations','-o','erc.rpt'],
                 ['export','netlist','--format','kicadxml','-o','Switching.xml'],
                 ['export','pdf','--no-background-color','--exclude-pdf-property-popups','-o','Switching.pdf']]:
        subprocess.run([check.cli,'sch',*args,'Switching.kicad_sch'],cwd=OUT,check=True)

def readxml(file):
    root=ET.parse(file)
    vals={c.get('ref'):c.findtext('value') for c in root.findall('components/comp')}
    pins={k:{} for k in vals}
    for wire in root.findall('nets/net'):
        n=wire.get('name').lstrip('/')
        for item in wire.findall('node'):
            r,p=item.get('ref'),item.get('pin')
            assert p not in pins[r]
            pins[r][p]=None if n.startswith('unconnected-') else n
    return pins,vals

sw,val=readxml(OUT/'Switching.xml')
meter,mval=readxml(check.ROOT/'Hardware'/'Readout.xml')

def asrow(data,r):
    return [data[r][str(i)] for i in range(1,len(data[r])+1)]

def save(name,headers,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(headers.split('|'))
        writer.writerows([[f'{v:.8f}'.replace('.',',') if isinstance(v,float) else v for v in row] for row in rows])

def check_fixed():
    expected={
        'J1':'E1_P E1_N','J2':'E2_P E2_N','J3':'RANGE RNG_N','J4':'DGND NEG FET LAB5',
        'J5':'E1_P E1_N','J6':'V2_P V2_N','J7':'F_P DRAIN','J8':'KAT SENSE','J9':'E2_N',
        'R1':'SENSE R_RET','JP1':'D_P ANOD','JP2':'R_RET D_N','R5':'PARK E2_N','R6':'G_OFF SOURCE'}
    for n,name in zip([1,2,3,*range(10,21)],
       'GATE DRAIN SOURCE KAT ANOD ANOD ANOD D_P SENSE SENSE R_RET R_RET R_RET D_N'.split()):
        expected['X'+str(n)]=name
    assert set(sw)==set(expected)|{'S1','S2','S3','S4'}
    for r,names in expected.items():assert asrow(sw,r)==names.split(),r
    for r,v in [('R1','1k'),('R5','10k'),('R6','100k')]:assert val[r]==v
    for r in ['RS1','RS2']:assert mval[r]=='0R5'
    for r in ['R3','R4','R5']:assert mval[r]=='10k'
    for r,n in [('R3','NEG'),('R4','FET'),('R5','LAB5')]:
        assert asrow(meter,r)==['3V3',n]
    for r in ['S1','S2','S3','S4']:
        assert set(sw[r])=={'C1','C2','C3'}|set(map(str,range(1,13)))
        assert val[r]==('71A30-01-3-02N' if r=='S1' else '71A30-03-3-03N')
        for k in ([3,4,7,8,11,12] if r=='S1' else [4,8,12]):assert sw[r][str(k)] is None
    with (OUT/'Parts.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.reader(f,delimiter=';'))[1:]
        assert {k:v for k,v,count,detail in rows}==val and len(rows)==len(val)
        assert [k for k,v,count,detail in rows if count=='0']==['S3','S4']
    # За разъёмами проверяем реальное назначение выводов на соседних листах.
    assert ps.net['J2']=={1:'E1_P',2:'E1_N'} and ps.net['J3']=={1:'E2_P',2:'E2_N'}
    assert ps.net['J4'][1]==ps.net['R209'][2]==ps.net['R210'][2]
    assert ps.net['J4'][2]==ps.net['J3'][2]
    jp=['DGND NEG FET LAB5','V1P V1N','V2P V2N','I1P I1N','I2P I2N','IGND']
    for i,ns in enumerate(jp,2):assert asrow(meter,'J'+str(i))==ns.split()
    assert [meter['M1'][k] for k in ['8.1','8.2','8.3']]==['NEG','FET','LAB5']
    assert [meter['U5']['1'],meter['U6']['1']]==['IGND','IGND']
    for i in (1,2):assert asrow(meter,'RS'+str(i))==asrow(meter,'J'+str(i+4))
    harness=[]
    for i in range(1,10):
        src='J'+str(i)
        dst='J'+str(i+1 if i<=3 else i-2)
        for k,name in enumerate(asrow(sw,src),1):
            target=ps.net[dst][k] if i<=3 else meter[dst][str(k)]
            harness.append([src+'.'+str(k),name,'Power' if i<=3 else 'Readout',dst+'.'+str(k),target])
    save('Harness.csv','Панель|Цепь панели|Блок|Разъём блока|Цепь блока',harness)
    assert len(harness)==19
    permanent={}
    removable={}
    for ref,pp in sw.items():
        target=removable if ref in ['JP1','JP2','R1'] else permanent
        for pad,n in pp.items():
            # На листе Power обозначение S2.3 уже относится к полюсу целиком.
            if n is not None:
                contact=f'{ref}[{pad}]' if ref.startswith('S') else f'{ref}.{pad}'
                target.setdefault(n,[]).append(contact)
    assert all(len(row)>=2 for row in permanent.values())
    wiring=[[n,', '.join(sorted(rr)),', '.join(removable.get(n,[]))]
            for n,rr in sorted(permanent.items())]
    save('Wiring.csv','Цепь|Постоянно соединить на панели|Съёмная деталь на лицевой стороне',wiring)
    return f'Панель по XML KiCad. Элементов — {len(sw)}, выводов — {sum(map(len,sw.values()))}. Проверено жил жгута — {len(harness)}.'

def contacts(lab,sign):
    # Grayhill 71, 30°, три полюса на галету. Положение 1 соединяет C1–1, C2–5, C3–9.
    for r in ['S1','S2','S3','S4']:
        pos=(1 if sign<0 else 2) if r=='S1' else {1:1,2:2,5:3}[lab]
        for pole in range(3):
            common='C'+str(pole+1)
            throw=str(pole*4+pos)
            yield r,common,throw,sw[r][common],sw[r][throw]

def graph(lab,sign):
    groups=[{n} for n in {v for p in sw.values() for v in p.values()} if n]
    def group(n):return next(g for g in groups if n in g)
    for r,c,p,a,b in contacts(lab,sign):
        if b is None:continue
        one,two=group(a),group(b)
        if one!=two:
            groups.remove(two)
            one.update(two)
    return group

def check_modes():
    rows=[]
    for lab,sign in product([1,2,5],[-1,1]):
        group=graph(lab,sign)
        fet=lab==2
        dg={'DGND'}|({'NEG'} if sign<0 else set())|{1:set(),2:{'FET'},5:{'LAB5'}}[lab]
        assert group('DGND')==dg
        for n in {'NEG','FET','LAB5'}-dg:assert group(n)=={n}
        assert group('RANGE')==({'RANGE'} if fet else {'RANGE','RNG_N'})
        assert group('E2_P')=={'E2_P','V2_P','F_P' if fet else 'D_P'}
        gs,ss=('E1_N','E1_P') if sign<0 else ('E1_P','E1_N')
        if fet:
            assert group('GATE')=={'GATE','G_SEL',gs}
            assert group('SOURCE')=={'E2_N','V2_N','SOURCE','S_SEL',ss}
            assert group('PARK')=={'PARK','SENSE'}
            assert group('D_P')=={'D_P'} and group('D_N')=={'D_N'}
        else:
            assert group('E2_N')=={'E2_N','D_N'}
            assert group('GATE')=={'GATE','G_OFF'} and group('SOURCE')=={'SOURCE'}
            assert group('PARK')=={'PARK','F_P'}
            assert group('SENSE')=={'SENSE','V2_N'}
            assert group(gs)=={gs,'G_SEL'} and group(ss)=={ss,'S_SEL'}
        # Для прозвонки указаны и незадействованные положения, без перемычек и шунтов.
        for r,c,p,a,b in contacts(lab,sign):
            rows.append([lab,sign,r,c,p,a,b or 'Свободен',10 if fet else 25,
                         *[int(n not in dg) for n in ['NEG','FET','LAB5']]])
    save('Contacts.csv','Работа|S1|Секция|Общий|Замкнут с|Общая цепь|Ответная цепь|E2 макс., В|NEG|FET|LAB5',rows)
    return 'Шесть комбинаций работы и знака S1. Проверено 72 пары контактов. Связей DGND с аналоговыми цепями нет.'

def board(lab,sign,x,y,*,dut=1,fet=1,bjt=1,rc=.05,absent='',e2=True):
    """Формируем цепь из всех замкнутых секций реального селектора."""
    options=dict(lab=lab,pol=sign,dut=dut,fet=fet,bjt=bjt,rev5=0)
    # Берём параметры и библиотеки стенда. Все соединения строим по листу панели.
    lines=[s for s in check.variant(**options).splitlines() if s.startswith('.') and s!='.end']
    lines+=['.options itl1=500 reltol=1e-6 abstol=1e-12 vntol=1e-8',
            '* Power secondary circuits with the external range contact removed']
    for i,portion,active in [(1,x,lab==2),(2,y,e2)]:
        src=ps.channel(i,portion,enabled=active,bench=options)
        lines.extend(s for s in src.splitlines() if not s.startswith(('Rrange ','Rwire')))
    def pin(r,k=1):return '/'+sw[r][str(k)]
    def ports(r):return ' '.join('/'+t for t in asrow(sw,r))
    for j in range(1,4):
        for k in (1,2):
            lines.append(f'RW{j}_{k} {ps.node("J"+str(j+1),k)} {pin("J"+str(j),k)} 1m')
    lines+=['* Break-before-make switches, steady state only',
            'Vlogic VDD /DGND 3.3','Rlogic /DGND 0 1Meg']
    for k in [2,3,4]:lines.append(f'Rpull{k} VDD {pin("J4",k)} 10k')
    for r,c,p,a,b in contacts(lab,sign):
        if b is not None:lines.append(f'R{r}_{c} /{a} /{b} {rc}')
    for r in ['R5','R6']:lines.append(f'{r} {ports(r)} {val[r]}')
    lines+=[f'XV1 {ports("J5")} VMETER',f'XV2 {ports("J6")} VMETER',
            f'XA1 {ports("J7")} IMETER',f'XA2 {ports("J8")} IMETER']
    for ref in ('JP1','JP2','R1'):
        value='1T' if lab==2 or ref==absent else (val[ref] if ref=='R1' else '10m')
        lines.append(f'RP{ref} {ports(ref)} {value}')
    if lab==2:
        lines.append(f'XA4 {pin("X1")} {pin("X2")} {pin("X3")} FET_BOARD')
        # Численная опора разомкнутых гнёзд без вставки и перемычек.
        lines+=['Rempty1 /ANOD /SENSE 1G','Rempty2 /D_P /SENSE 1G',
                'Rempty3 /R_RET /SENSE 1G','Rempty4 /D_N /SENSE 1G']
    else:
        lines.append('Rempty /SOURCE /DRAIN 1G')
        lines.append(f'XA3 {pin("X11")} {pin("X10")} INSERT')
        if lab==5:lines.append(f'XA5 {pin("X11")} {pin("X10")} BJT_BOARD')
    return '\n'.join([*lines,'.end',''])

def point(*args,**kw):
    d=board(*args,**kw)
    v=check.solve(d)
    def u(a,b):return v['/'+a.lower()]-v['/'+b.lower()]
    v1,v2,a1,a2=[v[k] for k in ['xv1.read','xv2.read','xa1.read','xa2.read']]
    return (v1,v2,a1,a2,u('GATE','SOURCE'),u('E2_P','E2_N'),
            *[u(n,'DGND') for n in ('NEG','FET','LAB5')]),v

def tests():
    rows=[]
    def test(name,lab,sign,x,y,rc,**kw):
        (v1,v2,a1,a2,gs,e2,neg,mode,id5),v=point(lab,sign,x,y,rc=rc,**kw)
        logic=[int(n>2.) for n in [neg,mode,id5]]
        assert all(abs(n-k*3.3)<.001 for n,k in zip([neg,mode,id5],logic))
        assert logic==[int(sign>0),int(lab!=2),int(lab!=5)],name
        assert abs(v['/park']-v['/e2_n'])<1e-5
        assert abs(v1-(v['/e1_p']-v['/e1_n']))<1e-6
        im=v2*.0009-.0005  # мА, делитель V2 со смещением
        if lab==2:
            assert abs(a2)<1e-6 and abs(gs-sign*v1)<.00001
            assert -1e-4<e2<10.001
            drop=2*rc*(a1+2*im)/1000
            assert abs(e2-v2-drop)<2e-6,(name,e2,v2,drop)
            assert abs(v2-a1*.0005+2*rc*im/1000-(v['/drain']-v['/source']))<2e-6
        else:
            assert abs(a1)<1e-6 and abs(gs)<1e-6 and -1e-4<e2<25.001
            if kw.get('absent'):
                # При обрыве возврата вольтметр может сам отдать до 0,5 мкА.
                assert abs(a2)<.00051,(name,a2)
                assert 24.99<e2<25.001
                if kw['absent']=='JP1':assert v2>24.97
                else:assert abs(v2)<.001
            else:
                drop=(a2+im)*(1000.01+2*rc)/1000+2*rc*im/1000
                assert abs(e2-v2-drop)<2e-6,(name,e2,v2,drop)
                dut=v['/anod']-v['/kat']
                assert abs(v2+2*rc*im/1000-dut-a2*.00051)<2e-6
        if kw.get('e2')==False:
            assert abs(e2)<.0001 and abs(a1)+abs(a2)<.00051
        assert max(abs(a1),abs(a2))<9.801
        rows.append([name,lab,sign,rc,x,y,kw.get('absent',''),int(kw.get('e2',True)),
                     *logic,v1,gs if lab==2 else '',e2,v2,a1,a2])
        return v1,v2,a1,a2
    for rc in [.05,.10]:
        for lab,sg in product([1,2,5],[-1,1]):
            test('Выход E2 отключён',lab,sg,.2 if lab==2 else 0.,1.,rc,dut=0,fet=0,bjt=0,e2=False)
            if lab==2:
                _,v,a,_=test('R3 и R4',lab,sg,.2,1.,rc,fet=0)
                assert abs(v-10)<.002 and abs(a-4.998)<.002
            else:
                _,v,_,a=test('R2',lab,sg,0.,.4,rc,dut=0,bjt=0)
                assert abs(v-5.994)<.005 and abs(a-3.994)<.003
                for absent in ['JP1','JP2','R1']:
                    test('Обрыв цепи',lab,sg,0.,1.,rc,dut=0,bjt=0,absent=absent)
        for i,name in enumerate(['Д223','Д9Б','Д814Д, прямое','Д814Д, обратное'],1):
            _,v,_,a=test(name,1,-1,0.,1. if i==4 else .4,rc,dut=i)
            assert 9.<a<9.8 and (.3<v<.9 if i!=4 else 12.8<v<12.9)
        for i,(name,sg,x,target) in enumerate([('КП303',-1,.1,2.125),('КП305',-1,.1,.5755),
                                               ('2N7000',1,.22,3.19)],1):
            v1,v,a,_=test(name,2,sg,x,1.,rc,fet=i)
            assert abs(v-10)<.002 and abs(a-target)<.002
        for b in range(1,6):
            _,v,_,a=test(f'КР198НТ1А, 5.{b}',5,-1,0.,.16,rc,bjt=b)
            assert .69<v<.78 and 3.2<a<3.31
    save('DC.csv','Проверка|Работа|S1|Контакт, Ом|Доля E1|Доля E2|Снято|E2 вкл.|NEG|FET|LAB5|V1, В|Uзи, В|E2, В|V2, В|A1, мА|A2, мА',rows)
    return [f'ngspice, .op, 25 °C. Проверено режимов — {len(rows)}, в том числе со снятыми деталями — {sum(bool(r[6]) for r in rows)}.',
            'Предел тока источников 9,8 мА. Два сценария сопротивления каждого замкнутого контакта — 50 и 100 мОм.',
            'Проверены код работы, знак, отбор тока V2, падение на контактах и шунте, возврат к E2_N и отключение E2.',
            'Расчёт стационарный. Механика переключателя, электрическая прочность, дребезг и переходные процессы не проверялись.']

def main():
    if not __debug__:raise SystemExit('Запустите без -O для проверки assert.')
    report=[check_fixed(),check_modes(),*tests()]
    for lab,args,kw in [(1,(-1,0.,1.),dict(dut=4)),(2,(-1,.1,1.),dict(fet=1)),(5,(-1,0.,.16),dict(bjt=1))]:
        d=board(lab,*args,**kw)
        (OUT/f'Lab{lab}.cir').write_text(d,'utf8')
    result='\n'.join(report)+'\n'
    (OUT/'validation.txt').write_text(result,'utf8')
    print(result)
if __name__=='__main__':main()



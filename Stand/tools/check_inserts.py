"""Сверка механики 10 и физического монтажа со схемами KiCad и панелью 09."""
from insert_dims import *
import csv
import itertools
import xml.etree.ElementTree as et
import ezdxf
from ezdxf import bbox
import pymupdf

if not __debug__:raise SystemExit('Запустите Python без ключа -O.')
log=[]
def read(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.reader(f,delimiter=';'))[1:]
def clean(s):return float(s.replace(',','.'))
def write(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf-8-sig') as f:csv.writer(f,delimiter=';').writerows(rows)
centres={r[0]:(clean(r[2]),clean(r[3])) for r in read(ROOT/'Mechanics'/'Panel.csv')}
placements=read(OUT/'Mounting.csv')
wires=[['Вставка','Цепь','Контакты для монтажа','Исходная цепь KiCad']]
tests=[['Вставка','Положение','Ожидаемое соединение','Проверка до установки образца']]
expected={'A3':{'XP1':'H','XP2':'L','VD1.A':'SI','VD2.A':'GE','VD3.A':'ZA',
                'VD1.K':'L','VD2.K':'L','VD3.K':'ZK'},
          'A4':{'XP1':'G','XP2':'D','XP3':'S'},
          'A5':{'XP1':'BUS','XP3':'PROBE'}}
for i in range(1,4):
    for pin,net in [('D',f'D{i}'),('G',f'G{i}'),('S','S')]:
        expected['A4'][f'VT{i}.{pin}']=net
    expected['A4'][f'R{i}.1']=f'G{i}'
    expected['A4'][f'R{i}.2']='S'
for i,net in enumerate('P1_2 P1_2 BUS P4 P5 BUS P7 BUS BUS BUS BUS P12 NC NC'.split(),1):expected['A5'][f'DA1.{i}']=net
def rename(device,pin):
    if device.startswith('XP'):return device
    if device.startswith('VD'):return device+'.'+['A','K'][pin-1]
    if device.startswith('VT'):return device+'.'+['D','G','S'][pin-1]
    return f'{device}.{pin}'
def join(group,sets):
    result=set(group)
    for members in sets[:]:
        if result&members:
            result.update(members)
            sets.remove(members)
    sets.append(result)
def linked(groups,pin):
    return next((s for s in groups if pin in s),{pin})
def apply(groups,pins,contacts):
    for c in contacts:
        nets={pins[i-1] for i in c if pins[i-1]!='NC'}
        if nets:join(nets,groups)
for n in names:
    x0,y0=origins[n]
    for tag,num,x,y in plugs[n]:
        row,=[r for r in placements if r[0]==n and r[2]==tag]
        assert (x0+x,y0+y)==centres['X'+str(num)]==(int(row[8]),int(row[9]))
        assert row[7]=='X'+str(num)
    proj=projects[n]
    tree=et.parse(ROOT/proj/(proj+'.xml'))
    nets={}
    endpoints={}
    for net in tree.findall('nets/net'):
        name=net.get('name').lstrip('/')
        nodes=net.findall('node')
        if name.startswith('unconnected-'):
            assert len(nodes)==1
            name='NC'
        for node in nodes:
            ref,k=node.get('ref'),int(node.get('pin'))
            if ref in aliases[n]:
                assert aliases[n][ref][k-1]==name
            else:
                point=rename(ref,k)
                endpoints[point]=name
                nets.setdefault(name,[]).append(point)
    assert expected[n]==endpoints,(n,expected[n],endpoints)
    for tag,ports in routing[n].items():
        for pin,net in enumerate(ports,1):
            nets.setdefault(net,[]).append(f'{tag}.{pin}' if tag.startswith('SA') else tag)
    if n=='A5':
        nets['PROBE'].append('XP2')
        assert sorted(nets['BUS'])==sorted(['XP1']+[f'DA1.{k}' for k in (3,6,8,9,10,11)])
    for k,pts in sorted(nets.items()):
        assert len(pts)>=2
        wires.append([n,k,'   '.join(pts),'Оставить каждый контакт свободным' if k=='NC' else '/'+k])
    states=0
    if n in ('A3','A4'):
        for pos in (1,2,3):
            for rev in ((0,1) if n=='A3' else (0,)):
                groups=[]
                apply(groups,routing[n]['SA1'],[(1,pos+1,5),(6,pos+6,10)])
                if n=='A3':
                    apply(groups,routing[n]['SA2'],[(1+rev,2+rev),(4+rev,5+rev)])
                    high='SI' if pos==1 else 'GE' if pos==2 else ('ZK' if rev else 'ZA')
                    low='L' if pos<3 else ('ZA' if rev else 'ZK')
                    assert high in linked(groups,'H') and low in linked(groups,'L')
                    assert not linked(groups,'L')&linked(groups,'H')
                    assert linked(groups,'H')&{'SI','GE','ZA','ZK'}=={high}
                    tests.append([n,f'SA1 = {pos}, SA2 = '+('ОБР' if rev else 'ПР'),f'XP1 → {high}, XP2 → {low}','XP1 и XP2 разомкнуты между собой'])
                else:
                    assert linked(groups,'G')=={'G',f'G{pos}'} and linked(groups,'D')=={'D',f'D{pos}'}
                    tests.append([n,f'SA1 = {pos}',f'XP1 → VT{pos}.G, XP2 → VT{pos}.D, XP3 → все S','Остальные G и D отключены от SA1'])
                states+=1
    else:
        for i,(jack,x,pad) in enumerate(jacks):
            opt=routing[n][jack][0]
            real={int(node.split('.')[1]) for node in nets[opt] if node.startswith('DA1.')}
            assert real==set(map(int,pad.split('+'))) and opt==aliases[n]['XP2'][i+1]
            assert opt!='BUS'
            tests.append([n,f'XP2 → {jack} (5.{i+1})',f'XP3 → DA1, выводы {pad}','Остальные J не соединены с XP3'])
            states+=1
    log.append(f'{n}. Сверены контакты {proj}.xml, штекеры и {states} положений коммутации.')
    tree=et.parse(OUT/(n+'_Print.svg'))
    assert tree.getroot().attrib['viewBox']==f'0 0 {width[n]} 80'
    assert n in list(tree.getroot().itertext())
write('Wiring.csv',wires)
write('Continuity.csv',tests)
assert len(tests)==15
log.append('Панель 09. Совпали все 7 осей штекеров, проверены размеры 3 SVG.')
assert len(list((OUT/'DXF').glob('*.dxf')))==11
for path in sorted((OUT/'DXF').glob('*.dxf')):
    doc=ezdxf.readfile(path)
    audit=doc.audit()
    assert not audit.errors and not audit.fixes and doc.units==4
    model=doc.modelspace()
    outlines=list(model.query('*[layer=="OUTLINE"]'))
    assert len(outlines)==1 and all(e.closed for e in model.query('LWPOLYLINE'))
    n=path.stem[:2]
    ext=bbox.extents(outlines)
    def nearby(a,b):return abs(a-b)<.001
    if path.stem.startswith('SA'):
        w,h=27,12
        count=3 if path.stem=='SA1' else 2
        exp=[(x+13.5,6-y,d) for x,y,d,role in switch_drill(count)]
    elif path.stem=='A5_Jacks':
        w,h=57,9
        exp=[(x-9.5,6,2.45) for tag,x,_ in jacks]
    elif path.stem.startswith('Jig'):
        n='A4' if path.stem=='Jig_A4' else 'A3'
        w,h=width[n],80
        exp=[(x,80-y,4.1) for tag,num,x,y in plugs[n]]
    else:
        w,h=width[n],80
        hn=list(holes(n,path.stem.endswith('Lid')))
        exp=[(x,80-y,a) for tag,x,y,a,b in hn if a==b]
        slots=list(model.query('*[layer=="SLOT"]'))
        assert len(slots)==sum(1 for t,x,y,a,b in hn if a!=b)
        for tag,x,y,a,b in hn:
            if a==b:continue
            assert any(all(nearby(e,t) for e,t in zip((k.center.x,k.center.y,k.size.x,k.size.y),(x,h-y,a,b))) for k in (bbox.extents([s]) for s in slots))
    assert ext.extmin.isclose((0,0,0)) and ext.extmax.isclose((w,h,0))
    actual=[(s.dxf.center.x,s.dxf.center.y,s.dxf.radius*2) for s in model.query('CIRCLE')]
    assert len(actual)==len(exp) and all(any(all(nearby(e,t) for e,t in zip(pt,k)) for k in actual) for pt in exp)
log.append('11 файлов DXF. Контуры замкнуты. Центры отверстий и размеры пазов сверены. Ошибок аудита ezdxf нет.')
pdf=pymupdf.open(OUT/'output'/'pdf'/'Inserts.pdf')
u=72/25.4
assert len(pdf)==len(pdf.get_toc())==7
for p in pdf:
    assert abs(p.rect.width/u-297)<.001 and abs(p.rect.height/u-210)<.001
    assert all(p.rect.contains(pymupdf.Rect(w[:4])) for w in p.get_text('words'))
    for font in p.get_fonts():
        if font[2]=='TrueType':assert pdf.extract_font(font[0])[3]
bars=[]
for stroke in pdf[-1].get_drawings():
    for segment in stroke['items']:
        if segment[0]!='l':continue
        a,b=segment[1:3]
        if abs(a.y-b.y)<.01:bars.append(((a.x+b.x)*.5/u,a.y/u,abs(a.x-b.x)/u))
assert any(abs(w-100)<.002 for x,y,w in bars)
for bx,n in zip((15,103,207),names):
    for tag,num,x,y in plugs[n]:
        assert any(abs(px-bx-x)<.002 and abs(py-108-y)<.002 and abs(w-7)<.002 for px,py,w in bars)
log.append('7 листов A4. На стр. 7 сверены оси штекеров с геометрией вставок и контрольная длина 100 мм.')
log.append('Проверена расчётная коммутация по таблице C&K и экспортам KiCad. Физической прозвонки и испытаний не проводилось.')
(OUT/'Checks.txt').write_text('\n'.join(log)+'\n',encoding='utf8')
print('\n'.join(log))


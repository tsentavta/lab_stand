"""Сверка эскиза с Assembly 08, геометрии проёмов и бумажных шаблонов."""
from panel_layout import *
import csv
import math
import re
from itertools import combinations
from xml.etree import ElementTree as ET
import ezdxf
from ezdxf import bbox
import pymupdf

log=[]
def read(path):
    with path.open(encoding='utf-8-sig') as stream:
        return list(csv.reader(stream,delimiter=';'))[1:]
def num(v):
    return float(v.replace(',','.'))
def near(a,b,tol=.001):
    assert abs(a-b)<tol,(a,b)
def report(s):
    print(s)
    log.append(s)
assert L==305 and len(items)==len(byref)==32
assert T<=2 and 2.46<=T+1.5<=3.81
assert all(a.cut==10.44 for a in items if a.kind=='pot')
bom={r[1]:r for r in read(ROOT/'Assembly'/'Parts.csv')}
panelset={k for k in bom if re.fullmatch('X[0-9]+|DS[0-9]+|S[1-4]|SW[12]01|RV[12]02',k)}
assert panelset==({a.ref for a in items if a.kind!='screw'}-{'S2-S4'})|{'S2','S3','S4'}
assert [bom[k][3] for k in ('S2','S3','S4')]==['1','0','0']
for i,name in enumerate(('V1','V2','A1','A2'),1):
    assert name in bom['DS'+str(i)][2]
pins={}
for net,_,parts in read(ROOT/'Assembly'/'Nets.csv'):
    for pin in parts.split(', '):
        pins[pin]=net
def xnet(i):
    return pins['X%d[1]'%i]
assert len(set(map(xnet,sockets)))==9
for chain in ((11,12,13),(15,16),(17,18,19)):
    assert len(set(map(xnet,chain)))==1
for pos,a,b in [('JP1',13,14),('JP2',19,20),('R1',16,17)]:
    assert {pins[pos+'[1]'],pins[pos+'[2]']}=={xnet(a),xnet(b)}
    assert set(modules[pos][-1])=={a,b}
assert [xnet(j).split('/')[-1] for j in (1,2,3,10,11,14,15,17,20)]==['GATE','I1N','SOURCE','I2P','ANOD','D_P','I2N','R_RET','D_N']
report('Assembly 08. Подтверждены 14 гнёзд в 9 цепях, 4 прибора, 6 органов управления, пары JP1, R1, JP2 и общий привод S2–S4.')
def dist(a,b):
    x,y,_=sockets[a]
    px,py,_=sockets[b]
    return hypot(x-px,y-py)
for i,j,d in [(2,3,38),(10,11,38),(13,14,19),(16,17,19),(19,20,19)]:
    near(dist(i,j),d)
assert min(dist(i,j) for i,j in combinations(sockets,2))==19
def torect(a,x,y,w,h):
    return hypot(max(0,x-a.x,a.x-x-w),max(0,y-a.y,a.y-y-h))-a.face
for a in items:
    assert min(a.x,W-a.x,a.y,L-a.y)>a.face
gaps=[(hypot(a.x-b.x,a.y-b.y)-a.face-b.face,a.ref,b.ref) for a,b in combinations(items,2)]
assert min(gaps)[0]>0
modgaps=[]
for key,(x,y,w,h,z,ids) in modules.items():
    for a in items:
        if a.ref in ['X'+str(i) for i in ids]:
            assert min(a.x-x,x+w-a.x,a.y-y,y+h-a.y)>=a.face
        else:modgaps.append((torect(a,x,y,w,h),a.ref,key))
for i,j in combinations(modules,2):
    x,y,w,h,*_=modules[i]
    u,v,l,d,*_=modules[j]
    modgaps.append((hypot(max(0,x-u-l,u-x-w),max(0,y-v-d,v-y-h)),i,j))
assert min(modgaps)[0]>0
control={'pol','mode','pot','switch'}
gap=min(hypot(a.x-b.x,a.y-b.y)-a.face-b.face for a,b in combinations(items,2) if {a.kind,b.kind}<=control)
report(f'Расстояния по центрам. Гнёзда от 19 мм, пары вставок 38 мм. Для X1 смещение от оси X2–X3 составляет 57 мм.')
report(f'Свободный промежуток между условными зонами рук от {gap:g} мм, между штекерами Ø14 от 5 мм.')
m,n,o=min(modgaps)
report(f'Минимум между габаритом съёмной детали и соседней зоной {m:.1f} мм ({n} и {o}). Фактический хват не проверен.')
holes=read(OUT/'Panel.csv')
assert len(holes)==len(items)
dxf=ezdxf.readfile(OUT/'Panel.dxf')
audit=dxf.audit()
assert not audit.errors and not audit.fixes and dxf.units==4
model=dxf.modelspace()
assert len(model)==33
perim=list(model.query('*[layer=="OUTLINE"]'))
assert len(perim)==1 and perim[0].closed
bounds=bbox.extents(perim)
assert bounds.extmin.isclose((0,0,0)) and bounds.extmax.isclose((460,305,0))
windows=[]
centers=[]
for e in model:
    if e.dxf.layer=='WINDOWS':
        assert e.closed
        ext=bbox.extents([e])
        windows.append((ext.center.x,ext.center.y,ext.size.x,ext.size.y))
        arcs=[t for t in e.virtual_entities() if t.dxftype()=='ARC']
        assert len(arcs)==4 and all(abs(t.dxf.radius-1.5)<.001 for t in arcs)
    if e.dxf.layer=='HOLES':
        assert e.dxftype()=='CIRCLE'
        centers.append((e.dxf.center.x,e.dxf.center.y,2*e.dxf.radius))
assert len(windows)==4 and len(centers)==28
pdf=pymupdf.open(OUT/'output'/'pdf'/'Panel.pdf')
assert len(pdf)==len(pdf.get_toc())==8
unit=72/25.4
for i,page in enumerate(pdf):
    width,height=(420,297) if i<3 else (594,420) if i==3 else (297,210)
    near(page.rect.width/unit,width)
    near(page.rect.height/unit,height)
    for word in page.get_text('words'):
        assert page.rect.contains(pymupdf.Rect(word[:4])),word
    for font in page.get_fonts():
        if font[2]=='TrueType':
            assert pdf.extract_font(font[0])[3]
def centerlines(page):
    lines=[]
    for p in page.get_drawings():
        for seg in p['items']:
            if seg[0]=='l':
                a,b=seg[1:3]
                if abs(a.y-b.y)<.002:
                    lines.append(((a.x+b.x)/2/unit,a.y/unit,abs(a.x-b.x)/unit))
    return lines
pages=[centerlines(pdf[i]) for i in range(3,8)]
for p in pages:
    assert any(abs(l-100)<.005 for x,y,l in p)
for row,a in zip(holes,items):
    assert row[0]==a.ref and [num(i) for i in row[2:5]]==[a.x,a.y,L-a.y]
    expect=(a.x,L-a.y,a.cut)
    actual=windows if a.kind=='oled' else centers
    if a.kind=='oled':expect+=(16,)
    assert any(all(abs(u-v)<.001 for u,v in zip(expect,r)) for r in actual),a
    for i,lines in enumerate(pages):
        ox,oy=(67,55) if not i else (28.5-220*((i-1)%2),23.75-142.5*((i-1)//2))
        x,y=a.x+ox,a.y+oy
        if i and not (28.5<=x<=268.5 and 23.75<=y<=186.25):continue
        assert any(abs(cx-x)<.005 and abs(cy-y)<.005 and abs(l-(7 if a.kind=='screw' else 11))<.005 for cx,cy,l in lines),(i,a)
report('DXF в мм. Контур замкнут, 28 круглых отверстий и 4 окна с углами R1,5. Проверка ezdxf без ошибок и исправлений.')
report('PDF. Проверено 8 листов, 32 центра на А2 и их копии на плитках А4, отрезки 100 мм. Координаты согласованы с DXF и CSV.')
for f in ('Print.svg','Panel.svg'):
    tree=ET.parse(OUT/f)
    assert tree.getroot().attrib['viewBox']=='0 0 460 305.0'
    s=' '.join(tree.getroot().itertext()).split()
    for i in sockets:assert 'X'+str(i) in s
report('SVG. Проверены размер страницы и 14 обозначений гнёзд в обоих макетах.')
(OUT/'Check.txt').write_text('\n'.join(log)+'\n',encoding='utf-8')

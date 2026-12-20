"""Примерка PCB4 на общем дне, сохранение PCB1, PCB2 и PCB3 из сборки 13."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb4_project import *
from panel_layout import L,ANGLE,FRONT,T,items,byref
import FreeCAD as App
import Part
V=App.Vector
def cyl(x,y,z,r,h):return Part.makeCylinder(r,h,V(x,y,z))
def box(x,y,z,w,h,d):return Part.makeBox(w,h,d,V(x,y,z))
def reserve(item):
    a=item
    s=box(a.x-a.keep_w/2,L-a.y-a.keep_h/2,-a.depth,a.keep_w,a.keep_h,a.depth-T)
    s.rotate(V(),V(1,0,0),ANGLE)
    s.translate(V(0,0,FRONT))
    return s
def separate(a,b):
    if a.BoundBox.intersect(b.BoundBox):
        assert a.common(b).Volume<.00001,(a.BoundBox,b.BoundBox)
def export(name,ls):
    out=dest/name
    Part.makeCompound(ls).exportStep(str(out))
    data=Part.read(str(out))
    assert len(data.Solids)==sum(len(s.Solids) for s in ls)
    assert all(s.isValid() and s.Volume>0 for s in data.Solids)
    log.append(f'{name} после повторного чтения — {len(data.Solids)} корректных твёрдых тел.')
prev=Part.read(str(root/'PCB3'/'Stand_13.step'))
orig=Part.read(str(root/'PCB2'/'Base_12.step'))
baseplate,=[s for s in prev.Solids if abs(s.Volume-orig.Volume)<.001 and (s.BoundBox.Center-orig.BoundBox.Center).Length<.001]
assert abs(orig.common(baseplate).Volume-orig.Volume)<1e-4
old=[s for s in prev.Solids if not s.isSame(baseplate)]
assert len(old)==len(prev.Solids)-1
a=Part.read(str(dest/'PCB4.step'))
assert all(s.isValid() and s.Volume>0 for s in a.Solids)
b=a.BoundBox
assert abs(b.XMin)+abs(b.YMin)+abs(b.XMax-W)+abs(b.YMax-H)<.0001,b
a.translate(V(X,Y,10))
b=a.BoundBox
assert b.ZMin>2 and b.ZMax<23
env=box(X,Y,b.ZMin,W,H,b.ZLength)
log=[f'FreeCAD {".".join(App.Version()[:3])}. Примерка PCB4.step в Stand_13.step. Угол панели {ANGLE:.4f}°. Начало у переднего левого угла дна. X вправо, Y назад, Z вверх.',
    f'Сохранены все детали сборки 13, кроме дна. Число сохранённых тел — {len(old)}.',
    f'PCB4. Габарит X {X}…{X+W}, Y {Y}…{Y+H}, Z {b.ZMin:.3f}…{b.ZMax:.3f} мм с выводами. Между выводами и дном не менее {b.ZMin-2:.3f} мм.',
    f'Проекция ближайшей кромки PCB2 отстоит по Y на {132-Y-H} мм, PCB1 на {146-Y-H} мм.']
drill=read(dest/'Gerber'/'PCB4-NPTH.drl')
assert 'T1C3.200' in drill
holes=[tuple(map(float,r)) for r in re.findall(r'^X([\d.]+)Y([\d.]+)',drill,re.M)]
assert sorted(holes)==sorted((u,H-v) for u,v in posts)
mounts=[]
for x,y in holes:
    x+=X
    y+=Y
    baseplate=baseplate.cut(cyl(x,y,-1,1.6,4))
    post=cyl(x,y,2,3,8).cut(cyl(x,y,1,1.6,10))
    head=cyl(x,y,11.6,3,2.5)
    for s in a.Solids:
        separate(post,s)
        separate(head,s)
        separate(cyl(x,y,1,1.59,16),s)
    mounts.extend([post,head])
assert baseplate.isValid()
mounttable=rows(dest/'Mounting.csv')
assert len(mounttable)==16 and mounttable[:10]==rows(root/'PCB2'/'Mounting.csv')
for _,_,_,_,x,y,_,_ in mounttable:
    separate(cyl(int(x),int(y),-1,1.59,4),baseplate)
assert abs(orig.Volume-baseplate.Volume-6*3.141592653589793*1.6**2*2)<.0001
log.append('Совпали центры шести NPTH Ø3,2 и координаты стоек. Проверены проходы Ø3,18 в новом дне на 16 осях и в PCB4 на 6 осях. Проверены стойки Ø6 × 8 и головки Ø6 × 2,5 мм со стороны платы.')
fixtures={obj.ref:reserve(obj) for obj in items if obj.kind in ('mode','pol','jack','switch','pot')}
# От нижней плоскости печатной платы до Z=34 оставлено место на сопряжённый разъём и выход проводов.
plugs={}
for r,x,y,x1,y1,n,name in rows(dest/'Locations.csv'):
    if not r.startswith('J'):continue
    u,v,i,j=[float(t.replace(',','.')) for t in (x,y,x1,y1)]
    if r=='J9':pad_x,pad_y=2,2
    elif i==u:pad_x,pad_y=4,3
    else:pad_x,pad_y=3,4
    shape=box(X+min(u,i)-pad_x,Y+min(v,j)-pad_y,11.6,abs(u-i)+2*pad_x,abs(v-j)+2*pad_y,22.4)
    for s in list(plugs.values())+mounts:separate(s,shape)
    plugs[r]=shape
assert len(plugs)==20
for part in old+list(fixtures.values()):
    for part2 in [env]+mounts+list(plugs.values()):separate(part,part2)
separate(env,baseplate)
for r in ('S1','S2-S4'):
    zone=fixtures[r]
    gap=env.distToShape(zone)[0]
    d,connector=min((a.distToShape(zone)[0],n) for n,a in plugs.items())
    assert gap>0 and d>0
    log.append(f'{r}. До монтажной зоны глубиной {byref[r].depth} мм от габарита самой платы с компонентами {gap:.2f} мм. Ближайший резерв выхода проводов {connector}, до зоны {d:.2f} мм.')
log.append(f'Нет пересечений PCB4, опор и мест под ответные части 19 колодок и выход J9 до отметки Z=34 мм с корпусом, предыдущими платами и {len(fixtures)} монтажными зонами панели.')
log.append('Номинальная проверка. Проводка за пределами резервов, радиусы изгиба, гайки под дном, пайка, допуски и прогибы в модели не учтены.')
export('Base_14.step',[baseplate])
export('Stand_14.step',old+[baseplate,a]+mounts)
write(dest/'Fit.txt','\n'.join(log)+'\n')
print('OK',len(old),len(plugs),len(a.Solids))

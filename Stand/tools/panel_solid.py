"""Запускать python.exe из FreeCAD. Крепёжные резьбы и технологические зазоры не моделируются."""
from panel_layout import *
import FreeCAD as App
import Part
from itertools import combinations

V = App.Vector
doc = App.newDocument('Stand09')
report = []
objects = []
def box(x,y,z,w,d,h):
    return Part.makeBox(w,d,h,V(x,y,z))
def cylinder(x,y,z,r,h):
    return Part.makeCylinder(r,h,V(x,y,z))
def local(s):
    s.rotate(V(),V(1,0,0),ANGLE)
    s.translate(V(0,0,FRONT))
    return s
def add(name,shape,tilt=True,group='Stand'):
    if tilt:
        shape=local(shape)
    assert shape.isValid() and shape.Volume>0, name
    obj=doc.addObject('Part::Feature','Part_'+name)
    obj.Label=name
    obj.Shape=shape
    if not doc.getObject(group):
        doc.addObject('App::DocumentObjectGroup',group)
    doc.getObject(group).addObject(obj)
    objects.append((name,shape))

# В локальной системе Y идёт от оператора к задней кромке.
plate=box(0,0,-T,W,L,T)
for a in items:
    x,y=a.x,L-a.y
    if a.kind=='oled':
        window=box(x-14,y-8,-4,28,16,6)
        edges=[e for e in window.Edges if e.BoundBox.ZLength>5]
        cut=window.makeFillet(1.5,edges)
        add(a.ref,box(x-13,y-13,-7,26,26,5).fuse(box(x-12,y-6.5,-2,24,13,1.7)),group='Displays')
    else:
        cut=cylinder(x,y,-4,a.cut/2,6)
        r=a.cut/2-.15
        if a.kind=='screw':
            # Опоры доведены до стенок с подрезкой по внутренним плоскостям.
            if x==W/2:
                sy=y-6 if a.y<L/2 else y-12
                seat=box(x-6,sy,-T-10,12,18,10)
            else:
                seat=box(2 if x<W/2 else W-15,y-6,-T-10,13,12,10)
            seat=local(seat.cut(cylinder(x,y,-12,1.5,13))).common(box(2,2,2,W-4,D-4,140))
            add('Seat_'+a.ref,seat,False,'Mounts')
            body=cylinder(x,y,0,3,2.5).fuse(cylinder(x,y,-10,1.4,10))
        elif a.kind=='jack':
            body=cylinder(x,y,0,5,5).fuse(cylinder(x,y,-T,r,T)).fuse(cylinder(x,y,-18.5,3,18.5-T)).cut(cylinder(x,y,-11,2,17))
        else:
            deep,rad,dial={'pot':(24,11.35,17),'pol':(23,10,13),'mode':(35,10,13),'switch':(18,7,5)}[a.kind]
            stack=T
            if a.kind=='pot':
                # Bourns 3590, лист 3. Для зажима нужна суммарная толщина 2,46…3,81 мм.
                stack+=1.5
                spacer=cylinder(x,y,-stack,12,1.5).cut(cylinder(x,y,-4,a.cut/2,5))
                add('Spacer_'+a.ref,spacer,group='Mounts')
                r=9.525/2
            body=cylinder(x,y,-deep,rad,deep-stack).fuse(cylinder(x,y,-stack,r,stack+3))
            if a.kind=='switch':
                body=body.fuse(cylinder(x,y,0,dial,3)).fuse(cylinder(x,y,3,2.5,a.rise-3))
            else:
                body=body.fuse(cylinder(x,y,3,dial,a.rise-3))
        add(a.ref,body,group='Fittings')
    plate=plate.cut(cut)
plate=local(plate).cut(box(-2,D,0,W+4,10,200))
add('Panel',plate,False)
for y in ribs:
    add('Rib_'+str(y),box(16,L-y-6,-T-12,W-32,12,12),group='Mounts')
def top(y):
    return FRONT + y*SIN/COS - T/COS
def wall(name,x,w,y,dy):
    vertices=[V(x,Y,z) for Y,z in [(y,2),(y+dy,2),(y+dy,top(y+dy)),(y,top(y)),(y,2)]]
    add(name,Part.Face(Part.makePolygon(vertices)).extrude(V(w,0,0)),False)
add('Base',box(0,0,0,W,D,2),False)
wall('Left',0,2,0,D)
wall('Right',W-2,2,0,D)
wall('Front',2,W-4,0,2)
wall('Back',2,W-4,D-2,2)
for key,x,y,w,d,h in blocks:
    add(key,box(x,y,2,w,d,h-2),False,'Volumes')
for key,x,z,w,h,d in ports:
    add(key,box(x-w/2,D-2-d,z-h/2,w,d,h),False,'Volumes')
doc.recompute()

def check(shapes,title):
    count=checks=0
    for (a,sa),(b,sb) in combinations(shapes,2):
        count+=1
        if not sa.BoundBox.intersect(sb.BoundBox):
            continue
        checks+=1
        inter=sa.common(sb).Volume
        assert inter<1e-4,(a,b,inter)
    report.append(f'{title}. Пар {count}, булевых проверок после отсечения по габаритам {checks}, пересечений объёмов нет.')
check(objects,'Сборка')
# Жгуты и запас на изгиб учтены объёмами вместо номинальных тел.
boxes=[(a.ref,local(box(a.x-a.keep_w/2,L-a.y-a.keep_h/2,-a.depth,
                         a.keep_w,a.keep_h,a.depth-T))) for a in items]
check(boxes+[(n,s) for n,s in objects if n not in byref and not n.startswith(('Seat_','Spacer_')) and n!='Panel'],'Монтажные зоны')
from tempfile import TemporaryDirectory
with TemporaryDirectory(dir=OUT) as temp:
    dst=Path(temp)/'Stand.FCStd'
    doc.saveAs(str(dst))
    dst.replace(OUT/'Stand.FCStd')
for name,shapes in [('Panel',[plate]),('Stand',[s for n,s in objects])]:
    file=OUT/(name+'.step')
    Part.makeCompound(shapes).exportStep(str(file))
    back=Part.read(str(file))
    assert back.isValid() and len(back.Solids)==len(shapes)
    assert abs(back.Volume-sum(s.Volume for s in shapes))<.01
    bounds=back.BoundBox
    report.append(f'{file.name} после повторного чтения. Тел {len(back.Solids)}, габарит по осям {bounds.XLength:.2f} × {bounds.YLength:.2f} × {bounds.ZLength:.2f} мм.')
(OUT/'SolidCheck.txt').write_text('\n'.join(report)+'\n',encoding='utf-8')
print('\n'.join(report))

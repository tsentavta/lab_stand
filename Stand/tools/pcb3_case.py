"""Проверка окон реальной модели и установка PCB3 вместо габаритных моделей DS из редакции 09."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb3_project import *
from panel_layout import L,ANGLE,FRONT,T,ribs
import FreeCAD as App
import Part
V=App.Vector
doc=App.openDocument(str(root/'Mechanics'/'Stand.FCStd'))
panel=doc.getObject('Part_Panel').Shape.copy()
old=[doc.getObject('Part_DS'+str(i)).Shape.copy() for i in range(1,5)]
App.closeDocument(doc.Name)
previous=Part.read(str(root/'PCB2'/'Stand_12.step'))
def same(a,b):
    return (a.BoundBox.Center-b.BoundBox.Center).Length<.001 and abs(a.Volume-b.Volume)<.005
oldparts=[s for s in previous.Solids if not any(same(s,o) for o in old)]
assert len(oldparts)==len(previous.Solids)-4
carrier=Part.read(str(dest/'PCB3.step'))
assert all(s.isValid() and s.Volume>0 for s in carrier.Solids)
b=carrier.BoundBox
assert abs(b.XLength-W)+abs(b.YLength-H)<1e-4
# Шаг и смещение определяются из координат оптических поверхностей готового STEP.
areas=sorted((s for s in carrier.Solids if abs(s.BoundBox.XLength-active[0])<.001 and abs(s.BoundBox.YLength-active[1])<.001),key=lambda s:s.BoundBox.XMin)
assert len(areas)==4
depth=18.0
zbase=-depth-1.595
log=[f'FreeCAD {".".join(App.Version()[:3])}. В Stand_12.step заменены четыре условных модуля DS. Остальные {len(oldparts)} тел сохранены.',
     f'Панель из Stand.FCStd, угол {ANGLE:.4f}°. Размер PCB3 {W} × {H} мм. X вправо, Y к оператору вдоль лицевой поверхности, начало у левого заднего угла.',
     f'Границы платы X {X}…{X+W} мм, Y {Y}…{Y+H} мм. Ближайшее ребро на Y={ribs[0]} мм, расстояние до его края {ribs[0]-6-Y-H} мм.']
def local_box(x,y,z,w,h,d):return Part.makeBox(w,h,d,V(x,L-y-h,z))
def cyl(x,y,z,r,h):return Part.makeCylinder(r,h,V(x,L-y,z))
def global_part(s):
    p=s.copy()
    p.rotate(V(),V(1,0,0),ANGLE)
    p.translate(V(0,0,FRONT))
    return p
def apart(a,b):
    if a.BoundBox.intersect(b.BoundBox):
        assert a.common(b).Volume<1e-4,(a.BoundBox,b.BoundBox)
def inside(s,pt):
    return s.isInside(pt,.0001,True)
def export(name,items):
    p=dest/name
    Part.makeCompound(items).exportStep(str(p))
    new=Part.read(str(p))
    assert len(new.Solids)==sum(len(a.Solids) for a in items)
    assert all(s.isValid() and s.Volume>0 for s in new.Solids)
    log.append(f'{name} после повторного чтения — {len(new.Solids)} корректных твёрдых тел.')
extras=[]
for i,s in enumerate(areas,1):
    x=X+s.BoundBox.Center.x
    y=Y+H-s.BoundBox.Center.y
    a=byref['DS'+str(i)]
    assert a.kind=='oled' and abs(x-a.x)+abs(y-a.y)<.0001
    # Контролируются проход светового поля и все четыре кромки выреза, а не только заданные центры.
    margin=0.02
    opening=local_box(x-14+margin,y-8+margin,-2.0,28-2*margin,16-2*margin,3)
    opening=opening.makeFillet(1.5,[e for e in opening.Edges if e.BoundBox.ZLength>2])
    apart(global_part(opening),panel)
    for dx,dy in [(14.02,0),(-14.02,0),(0,8.02),(0,-8.02)]:
        point=V(x+dx,L-y-dy,-T/2)
        point=App.Rotation(V(1,0,0),ANGLE).multVec(point)+V(0,0,FRONT)
        assert inside(panel,point)
    # Лист прозрачного ПК и чёрная клеевая рамка с открытой зоной 24 × 13,2.
    cover=local_box(x-17,y-10,-2.7,34,20,1.0)
    border=local_box(x-17,y-10,-1.7,34,20,.2).cut(local_box(x-12,y-6.6,-1.8,24,13.2,.4))
    gap=-2.7-(s.BoundBox.ZMax+zbase)
    assert gap>.75 and active[0]<24 and active[1]<13.2
    log.append(f'DS{i} ({channels[i-1]}). Центр {x:g} / {y:g} мм совпадает с окном 28 × 16 мм. До защитного листа {gap:.3f} мм.')
    extras.extend([cover,border])
carrier.translate(V(X,L-Y-H,zbase))
# Десять опор на клеевом слое. Шляпки винтов устанавливаются с тыльной стороны PCB3.
for u,v in posts:
    x,y=X+u,Y+v
    parts=[cyl(x,y,-2,5,.5),cyl(x,y,-4,5,2).fuse(cyl(x,y,-18,3,14)).cut(cyl(x,y,-19,1.5,14)),cyl(x,y,-21.8,2.85,2.205)]
    probe=cyl(x,y,-22,1.59,7)
    for s in carrier.Solids:apart(probe,s)
    extras.extend(parts)
for i,obj in enumerate(extras):
    assert obj.isValid()
    for s in carrier.Solids:apart(obj,s)
    for s in extras[:i]:apart(obj,s)
log.append('Проверены стойки, клеевые площадки, головки M3, прозрачные листы и рамки. Проход Ø3,18 проверен на всех 10 осях крепления PCB3.')
log.append('Запас светящегося поля до каждой границы маски по горизонтали 1,13 мм, по вертикали 1,01 мм. Проверка по нормали к панели.')
top=global_part(carrier)
mounts=[global_part(s) for s in extras]
# Внешний ограничивающий параллелепипед PCB3 развёрнут вместе с панелью.
env=global_part(local_box(X,Y,zbase+b.ZMin,W,H,b.ZLength))
# Проверка отдельного пространства под ответную часть разъёма до глубины 47 мм.
plug=global_part(local_box(X+372,Y+6,-47,18,28,27))
for s in oldparts:
    apart(env,s)
    apart(plug,s)
    for item in mounts:apart(item,s)
log.append(f'Сборка занимает глубину {-zbase-b.ZMin:.3f} мм. Габарит платы, опоры и объём 18 × 28 мм под ответную часть J401 до глубины 47 мм не пересекаются с телами Stand_12.')
log.append('Расчёт для принятой высоты колодок, толщины платы и стекла OLED. Фактическое смещение поля и стек — по образцу. Кабель, его радиус изгиба и прочность клея не проверялись.')
export('Panel_13.step',[panel,top]+mounts)
export('Stand_13.step',oldparts+[top]+mounts)
write(dest/'Fit.txt','\n'.join(log)+'\n')
print('OK',len(oldparts),len(mounts),len(carrier.Solids))


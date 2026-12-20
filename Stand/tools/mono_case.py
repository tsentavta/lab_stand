"""Проверка общей платы в исходной механике с опорами на двух рёбрах."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mono_project import *
from panel_layout import L,ANGLE,FRONT,T,ribs,byref,items
import FreeCAD as App
import Part
V=App.Vector
doc=App.openDocument(str(root/'Mechanics'/'Stand.FCStd'))
case={o.Label:o.Shape.copy() for o in doc.Objects if o.Name.startswith('Part_') and o.Label not in ['Power','ADC','STM32','DS1','DS2','DS3','DS4']}
App.closeDocument(doc.Name)
panel=case['Panel']
carrier=Part.read(str(dest/'Mono.step'))
assert all(s.isValid() and s.Volume>0 for s in carrier.Solids)
b=carrier.BoundBox
assert abs(b.XLength-412)+abs(b.YLength-204)<.0001,b
print(b,flush=True)
carrier.rotate(V(),V(0,1,0),180)
# Экспорт KiCad использует начало у диэлектрика, до поверхности B.Cu ещё 0,085 мм.
carrier.translate(V(436,L-230,-48.585))
active=(21.74,11.18)
channels=['V1','V2','A1','A2']
areas=sorted((s for s in carrier.Solids if abs(s.BoundBox.XLength-active[0])<.001 and abs(s.BoundBox.YLength-active[1])<.001),key=lambda s:s.BoundBox.Center.x)
assert len(areas)==4,len(areas)
log=[f'FreeCAD {".".join(App.Version()[:3])}. Исходная панель Stand.FCStd, наклон {ANGLE:.4f}°.',
     'Габариты платы 412 × 204 мм. X = 24…436, Y = 26…230 мм от левого заднего угла вдоль панели.',
     'Монтаж со стороны F.Cu обращён к дну. Сторона B.Cu расположена на глубине 48,5 мм.']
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
    x=s.BoundBox.Center.x
    y=L-s.BoundBox.Center.y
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
    gap=-2.7-(s.BoundBox.ZMax)
    assert gap>.75 and active[0]<24 and active[1]<13.2
    log.append(f'DS{i} ({channels[i-1]}). Центр {x:g} / {y:g} мм совпадает с окном 28 × 16 мм. До защитного листа {gap:.3f} мм.')
    extras.extend([cover,border])

# Десять стоек М3 на рёбрах глубиной 12 мм. Учтены проход винтов и головки.
rows=['Опора;X платы;Y платы;X панели;Y панели;Длина стойки, мм']
solids=carrier.Solids
for j,y in enumerate(ribs):
    key='Rib_'+str(y)
    for i,u in enumerate([9,122,207,306,385]):
        x=436-u
        rows.append(f'H{j*5+i+1};{u};{y-26};{x};{y};35')
        case[key]=case[key].cut(global_part(cyl(x,y,-14,1.5,9)))
        post=cyl(x,y,-48.5,3,35).cut(cyl(x,y,-49,1.5,37))
        head=cyl(x,y,-52.385,2.85,2.205)
        probe=cyl(x,y,-51,1.59,6)
        for obj in solids:apart(probe,obj)
        extras.extend([post,head])
write(dest/'Mounting.csv','\ufeff'+'\n'.join(rows)+'\n')
for i,obj in enumerate(extras):
    assert obj.isValid()
    for s in solids:apart(obj,s)
    for s in extras[:i]:apart(obj,s)
log.append('Проверены стойки 35 мм, оптические рамки и головки М3. Проход Ø3,18 на десяти осях свободен.')
for a in items:
    if a.kind in ('oled','screw'):continue
    space=local_box(a.x-a.keep_w/2,a.y-a.keep_h/2,-a.depth,a.keep_w,a.keep_h,a.depth-T)
    for s in solids+extras:apart(space,s)
log.append('Монтажные зоны гнёзд глубиной 40 мм, регуляторов и переключателей из panel_layout.py не пересекаются со сборкой.')
top=global_part(carrier)
mounts=[global_part(s) for s in extras]
for key,old in case.items():
    for s in top.Solids+mounts:apart(old,s)
log.append(f'Нет пересечений с {len(case)} деталями и резервами корпуса, включая задние J10 и USB. Нижняя точка сборки на {top.BoundBox.ZMin-2:.2f} мм выше внутренней поверхности дна.')
log.append('Габаритные модели. Проверка не учитывает жгуты, изгиб USB, допуски конкретных деталей и прогиб платы.')
export('Stand_15.step',list(case.values())+[top]+mounts)
write(dest/'Fit.txt','\n'.join(log)+'\n')
print('\n'.join(log))

"""Установка PCB1 в копию сборки Stand 09. Запуск через FreeCAD 1.1."""
import FreeCAD as App
import Part
import csv,re
from pathlib import Path
V=App.Vector
root=Path(__file__).resolve().parents[1]
dst=root/'PCB1'
doc=App.openDocument(str(root/'Mechanics'/'Stand.FCStd'))
case={o.Label:o.Shape.copy() for o in doc.Objects if o.TypeId=='Part::Feature'}
App.closeDocument(doc.Name)
room=case.pop('Power').BoundBox
base=case.pop('Base')
assert base.BoundBox.ZMax==2
assert (room.XMin,room.YMin,room.ZMax,room.XLength,room.YLength)==(24,130,45,170,140)
board=Part.read(str(dst/'PCB1.step'))
assert all(s.isValid() and s.Volume>0 for s in board.Solids)
bb=board.BoundBox
assert all(abs(x-y)<1e-5 for x,y in [(bb.XMin,0),(bb.YMin,0),(bb.XMax,160),(bb.YMax,108)])
origin=V(29,146,10)
board.translate(origin)
b=board.BoundBox
margins=[b.XMin-room.XMin,room.XMax-b.XMax,b.YMin-room.YMin,room.YMax-b.YMax,b.ZMin-room.ZMin,room.ZMax-b.ZMax]
assert min(margins)>0
report=[f'FreeCAD {".".join(App.Version()[:3])}. Исходная сборка Stand.FCStd, резерв Power заменён на PCB1.step.',
        f'В STEP платы {len(board.Solids)} корректных твёрдых тел. Размер платы 160 × 108 мм. Все координаты в мм.',
        'Оси стенда от переднего левого нижнего угла. X вправо, Y от оператора, Z вверх.',
        'Граница платы по X 29…189, по Y 146…254. J101 обращён к задней стенке. Стойки Ø6 × 8.',
        f'Габарит по Z с выводами {b.ZMin:.3f}…{b.ZMax:.3f}.',
        'Запасы до границ Power слева, справа, спереди, сзади, снизу и сверху: '+', '.join(f'{v:.3f}' for v in margins)+'.']
# Проверяем реальные центры как по Excellon, так и по сквозным отверстиям STEP.
holes=[(6,102),(154,102),(6,6),(154,6)]
coords=[]
npth=(dst/'Gerber'/'PCB1-NPTH.drl').read_text()
tool=re.search(r'^T(\d+)C3\.200$',npth,re.M)[1]
active=False
for row in npth.splitlines():
    if re.fullmatch('T[0-9]+',row):active=row=='T'+tool
    if active and row.startswith('X'):coords.append(tuple(map(float,row[1:].split('Y'))))
assert sorted(coords)==sorted(holes)
mounts=[]
def cylinder(x,y,z,r,h):
    return Part.makeCylinder(r,h,V(x,y,z))
with (dst/'Mounting.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['Отверстие','X PCB1, мм','Y PCB1, мм','X дна, мм','Y дна, мм','Диаметр, мм','Высота стойки, мм'])
    for i,(x,y) in enumerate(holes,1):
        u,v=x+origin.x,y+origin.y
        w.writerow([f'H{i}',x,y,int(u),int(v),'3,2',8])
        base=base.cut(cylinder(u,v,-1,1.6,4))
        post=cylinder(u,v,2,3,8).cut(cylinder(u,v,1,1.6,10))
        assert post.isValid()
        mounts.append(post)
        for s in board.Solids:
            if s.BoundBox.intersect(post.BoundBox):assert post.common(s).Volume<1e-5
        probe=cylinder(u,v,-1,1.59,15)
        for s in [base]+board.Solids:
            if s.BoundBox.intersect(probe.BoundBox):assert probe.common(s).Volume<1e-5
assert base.isValid()
case['Base']=base
# Проверка увеличенным телом охватывает также свободное место между деталями.
env=Part.makeBox(b.XLength,b.YLength,b.ZLength,V(b.XMin,b.YMin,b.ZMin))
checks=0
for name,obj in case.items():
    for item in [env]+mounts:
        if item.BoundBox.intersect(obj.BoundBox):
            assert item.common(obj).Volume<1e-5,name
        checks+=1
report.append(f'Проверено {len(case)} объектов корпуса и соседних модулей, {checks} пар с габаритом платы и четырьмя стойками. Объёмных пересечений нет.')
report.append('Оси четырёх отверстий подтверждены по Excellon и проходом Ø3,18 в сборке. Проверка номинальная, без допусков производства.')
# Разъёмы в ответной части, гайки, проход жгутов и изгиб проводов здесь не смоделированы.
report.append('J106 и J108 представлены упрощённой геометрией. Жгуты, ответные части, вставки предохранителей, винты и гайки в проверку не входят.')
for filename,shapes in [('Base_PCB1.step',[base]),('Stand_PCB1.step',list(case.values())+mounts+[board])]:
    out=dst/filename
    Part.makeCompound(shapes).exportStep(str(out))
    copied=Part.read(str(out))
    expected=sum(len(s.Solids) for s in shapes)
    assert len(copied.Solids)==expected and all(s.isValid() for s in copied.Solids)
    report.append(f'{filename} после чтения — {expected} корректных твёрдых тел.')
(dst/'Fit.txt').write_text('\n'.join(report)+'\n',encoding='utf8')
print('Fit OK',len(case),checks,margins)

"""Сборка стенда с PCB1 и PCB2 на общем дне. FreeCAD 1.1."""
from pathlib import Path
import FreeCAD as App
import Part,csv,re
V=App.Vector
root=Path(__file__).resolve().parents[1]
dst=root/'PCB2'
doc=App.openDocument(str(root/'Mechanics'/'Stand.FCStd'))
case={o.Label:o.Shape.copy() for o in doc.Objects if o.TypeId=='Part::Feature'}
App.closeDocument(doc.Name)
base=case.pop('Base')
areas={r:case.pop(r).BoundBox for r in ('Power','ADC','STM32')}
d,m=areas['ADC'],areas['STM32']
assert (d.XMin,d.YMin,d.XMax,d.YMax,d.ZMax)==(215,130,333,260,44)
assert (m.XMin,m.YMin,m.XMax,m.YMax,m.ZMax)==(350,130,437,240,48)
assert base.BoundBox.ZMax==2
log=[f'FreeCAD {".".join(App.Version()[:3])}. Проверка файлов STEP и совместной сборки с корпусом Stand.FCStd.',
     'Все координаты в мм от переднего левого нижнего угла дна. X вправо, Y к задней стенке, Z вверх.',
     'Для платы PCB2 объединены зоны ADC и STM32, включая промежуток 17 мм. Проверена область X 215…437, Y 130…240, Z 2…44.']
def cyl(x,y,z,r,h):return Part.makeCylinder(r,h,V(x,y,z))
def separate(a,b,tolerance=1e-5):
    if a.BoundBox.intersect(b.BoundBox):
        assert a.common(b).Volume<tolerance,(a.BoundBox,b.BoundBox)
def envelope(bb):return Part.makeBox(bb.XLength,bb.YLength,bb.ZLength,V(bb.XMin,bb.YMin,bb.ZMin))
holes=[(5,101),(132,101),(213,101),(5,5),(130,5),(213,5)]
drill=(dst/'Gerber'/'PCB2-NPTH.drl').read_text()
tool=re.search(r'^T(\d+)C3\.200$',drill,re.M)[1]
selected=False
coords=[]
for row in drill.splitlines():
    if re.fullmatch('T[0-9]+',row):selected=row=='T'+tool
    if selected and row.startswith('X'):coords.append(tuple(map(float,row[1:].split('Y'))))
assert sorted(coords)==sorted(holes)
with (root/'PCB1'/'Mounting.csv').open(encoding='utf-8-sig') as f:
    previous=list(csv.reader(f,delimiter=';'))[1:]
assert len(previous)==4
mounts=[]
assemblies=[]
volumes=[]
rows=[['Плата','Отверстие','X платы, мм','Y платы, мм','X дна, мм','Y дна, мм','Ø, мм','Стойка, мм']]
for name,x,y,size,locations in [('PCB1',29,146,(160,108),[(int(r[1]),int(r[2])) for r in previous]),('PCB2',217,132,(218,106),holes)]:
    a=Part.read(str(root/name/(name+'.step')))
    assert all(s.isValid() and s.Volume>0 for s in a.Solids)
    bb=a.BoundBox
    assert abs(bb.XMin)+abs(bb.YMin)+abs(bb.XMax-size[0])+abs(bb.YMax-size[1])<1e-5
    if name=='PCB2':
        inside=[s for s in a.Solids if s.BoundBox.XMin>143.5 and s.BoundBox.XMax<198 and s.BoundBox.ZMax<5]
        assert len(inside)==9
        card=next(s for s in a.Solids if abs(s.BoundBox.XLength-70)<.01 and abs(s.BoundBox.YLength-82.5)<.01)
        gap=card.BoundBox.ZMin-max(s.BoundBox.ZMax for s in inside)
        assert gap>=9
        for part in inside:
            for s in a.Solids:
                if s.BoundBox.ZMax>5:separate(part,s)
        log.append(f'Между верхом 9 SMD-компонентов под M1 и нижней плоскостью модуля минимум {gap:.3f} мм до учёта пайки и выступов модуля.')
        idc=next(s for s in a.Solids if s.BoundBox.XMin>206 and s.BoundBox.ZMax>7)
        assert idc.BoundBox.XMin>card.BoundBox.XMax
        log.append(f'Между краем M1 и корпусом J308 по X остаётся {idc.BoundBox.XMin-card.BoundBox.XMax:.3f} мм без ответной части.')
        assert card.BoundBox.XMin+x>=m.XMin and card.BoundBox.XMax+x<=m.XMax
        log.append(f'Проекция платы M1 на дно X {x+card.BoundBox.XMin:.1f}…{x+card.BoundBox.XMax:.1f}, Y {y+card.BoundBox.YMin:.1f}…{y+card.BoundBox.YMax:.1f}.')
    a.translate(V(x,y,10))
    bb=a.BoundBox
    log.append(f'{name}. Тел {len(a.Solids)}. X {bb.XMin:g}…{bb.XMax:g}, Y {bb.YMin:g}…{bb.YMax:g}, Z {bb.ZMin:.3f}…{bb.ZMax:.3f}.')
    if name=='PCB2':
        margins=[bb.XMin-d.XMin,m.XMax-bb.XMax,bb.YMin-d.YMin,m.YMax-bb.YMax,bb.ZMin-2,d.ZMax-bb.ZMax]
        assert min(margins)>0
        log.append('Запас PCB2 слева, справа, спереди, сзади, до дна и по высоте до Z=44, мм — '+', '.join(f'{v:.3f}' for v in margins)+'.')
    volumes.append(envelope(bb))
    assemblies.append(a)
    for j,(u,v) in enumerate(locations,1):
        X,Y=x+u,y+v
        if name=='PCB1':assert (X,Y)==tuple(map(int,previous[j-1][3:5]))
        base=base.cut(cyl(X,Y,-1,1.6,4))
        post=cyl(X,Y,2,3,8).cut(cyl(X,Y,1,1.6,10))
        assert post.isValid()
        probe=cyl(X,Y,-1,1.59,15)
        for s in a.Solids:
            separate(probe,s)
            separate(post,s)
        separate(probe,base)
        mounts.append(post)
        rows.append([name,'H'+str(j),u,v,X,Y,'3,2',8])
assert base.isValid()
case['Base']=base
checks=0
for obj in case.values():
    for part in volumes+mounts:
        separate(part,obj)
        checks+=1
separate(*volumes)
log.append(f'Между границами PCB1 и PCB2 по X расстояние {volumes[1].BoundBox.XMin-volumes[0].BoundBox.XMax:g} мм.')
log.append(f'Проверено {checks} пар габаритов плат и стоек с {len(case)} элементами корпуса, включая резервы USB и J10. Пересечений объёмов нет.')
log.append('Проверены 10 стоек и 10 сквозных проходов Ø3,18 по осям отверстий. Номинальная геометрия без допусков.')
log.append('Упрощённая модель M1 по UM1724. Ответные части, кабели, пайка, предохранительные вставки и головки крепежа не моделируются.')
with (dst/'Mounting.csv').open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,delimiter=';').writerows(rows)
for filename,shapes in [('Base_12.step',[base]),('Stand_12.step',list(case.values())+mounts+assemblies)]:
    out=dst/filename
    Part.makeCompound(shapes).exportStep(str(out))
    copied=Part.read(str(out))
    count=sum(len(s.Solids) for s in shapes)
    assert len(copied.Solids)==count and all(s.isValid() for s in copied.Solids)
    log.append(f'{filename} после чтения — {count} корректных твёрдых тел.')
(dst/'Fit.txt').write_text('\n'.join(log)+'\n',encoding='utf8')
print('OK',len(case),checks,margins)


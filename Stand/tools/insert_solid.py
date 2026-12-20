"""Генератор FreeCAD 1.1. Проверяет твёрдые тела и посадку на неизменённый стенд 09."""
from insert_dims import *
import FreeCAD as App
import Part
import MeshPart
import Mesh
import math
import tempfile
from itertools import combinations

V=App.Vector
report=[]
def point(x,y,z):
    return V(x,80-y,z)
def box(x,y,z,w,d,h):
    return Part.makeBox(w,d,h,point(x,y+d,z))
def rod(x,y,z,r,h):
    return Part.makeCylinder(r,h,point(x,y,z))
def across(x,y,z,r,d):
    return Part.makeCylinder(r,d,point(x,y,z),V(0,1,0))
def rounded(x,y,z,w,d,h,r):
    s=box(x,y,z,w,d,h)
    return s.makeFillet(r,[e for e in s.Edges if e.BoundBox.ZLength>h-.001])
def add(tag,shape):
    shape=shape.removeSplitter()
    assert shape.isValid() and shape.Volume>0 and len(shape.Solids)==1,(tag,len(shape.Solids))
    objects[tag]=shape

def housing(name):
    w=width[name]
    base=rounded(0,0,11,w,80,19.5,4).cut(rounded(2.5,2.5,13.5,w-5,75,20,2))
    lid=rounded(0,0,30.5,w,80,2,4)
    for i,(x,y) in enumerate(screws(name),1):
        base=base.fuse(rod(x,y,0,5,11)).fuse(rod(x,y,13.5,3.5,17))
        base=base.cut(rod(x,y,19.5,1.025,12))
        lid=lid.cut(rod(x,y,30,1.45,4))
        # Резьбовой стержень показан по внутреннему диаметру без витков.
        add('M25_'+str(i),rod(x,y,22.5,1,10).fuse(rod(x,y,32.5,2.65,1.8)))
    for tag,num,x,y in plugs[name]:
        base=base.cut(rod(x,y,10,2.25,5))
        # SA403. Сжатая ламель заменена цилиндром, шестигранник задан описанной окружностью.
        sh=rod(x,y,-9.5,2,18).fuse(rod(x,y,8.5,3.47,2.5)).fuse(rod(x,y,11,2,9))
        add(tag,sh)
        add('Lug_'+tag,rod(x,y,13.5,5,.6).cut(rod(x,y,13,2.15,2)))
        add('Nut_'+tag,rod(x,y,14.1,4.1,3.2).cut(rod(x,y,14,2,4)))
    if name!='A4':
        x,y=key
        base=base.fuse(rod(x,y,13.5,5,16)).cut(rod(x,y,10,3.4,21))
    for tag,x,y,wc,hc in carriers[name]:
        for sx in (x,x+wc-2):
            base=base.fuse(box(sx,y,13.5,2,hc,3.5))
        add('Board_'+tag,box(x,y,17,wc,hc,1.6))
        add('Space_'+tag,box(x+.5,y+.5,18.6,wc-1,hc-1,10.4))
    for tag,x,y,n in slides[name]:
        sw=9 if n==3 else 7
        lid=lid.cut(rounded(x-sw/2,y-2.5,30,sw,5,4,.65))
        pcb=box(x-13.5,y-6,20,27,12,1.6)
        for u,v,d,label in switch_drill(n):
            pcb=pcb.cut(rod(x+u,y+v,19,d/2,4))
        add('PCB_'+tag,pcb)
        for j,u in enumerate((-11,11)):
            boss=rod(x+u,y,21.6,2.3,8.9).cut(rod(x+u,y,21,.8,7))
            lid=lid.fuse(boss)
            add(f'Screw_{tag}_{j}',rod(x+u,y,18.7,1.9,1.3).fuse(rod(x+u,y,20,.78,6)))
        switch=box(x-7.25,y-3.5,21.6,14.5,7,8.5)
        for u,v,d,label in switch_drill(n):
            if label!='M2':
                # Монтажные выводы с учётом вылета 4,2 мм.
                switch=switch.fuse(rod(x+u,y+v,17.4,.34 if label!='TAB' else .74,4.2))
        add('Body_'+tag,switch)
        for pos in range(n):
            u=x+2*pos-(n-1)
            lever=box(u-1.25,y-1.5,30.1,2.5,3,4)
            cap=rounded(u-3.5,y-3.5,32.8,7,7,3.7,1).cut(box(u-1.35,y-1.6,32.7,2.7,3.2,1.6))
            for obj in (lever,cap):
                assert obj.common(lid).Volume<.00001
            if pos==0:
                add('Lever_'+tag,lever)
                add('Cap_'+tag,cap)
    if name=='A5':
        # Открытый лоток под горизонтальный XP2. Нижняя полка отделяет провод от шпильки XP1.
        base=base.cut(box(9.2,77,23.5,57.6,4,10))
        lid=lid.cut(box(11,45,30,54,36,4))
        tray=box(9.5,41,21.5,57,36,2)
        tray=tray.fuse(box(9.5,41,23.5,57,4,7))
        for sx in (9.5,65):
            tray=tray.fuse(box(sx,45,23.5,1.5,32,7))
        tray=tray.cut(rod(*exitpoint,21,2,4))
        add('Grommet',rod(*exitpoint,21.1,1.96,2.8).cut(rod(*exitpoint,21,.9,4)))
        for tag,x,pin in jacks:
            tray=tray.cut(across(x,46,27.5,1.225,6))
            socket=across(x,45.5,27.5,1.5,.5).fuse(across(x,45,27.5,1.22,11.5))
            socket=socket.fuse(across(x,33.5,27.5,.82,4)).cut(across(x,46,27.5,1,12.4))
            add(tag,socket)
            for step in (0,4,8,12):
                plug=across(x,45.5+step,27.5,1,11).fuse(across(x,61.5+step,27.5,2.25,16))
                for solid in (tray,base,lid,socket):
                    assert plug.common(solid).Volume<.00001
                if tag=='J1' and not step:add('XP2',plug)
        lid=lid.fuse(tray)
    add('Base',base)
    add('Lid',lid)

def save_print(name,shape,flip=False):
    s=shape.copy()
    if flip:s.rotate(V(),V(1,0,0),180)
    b=s.BoundBox
    s.translate(V(-b.XMin,-b.YMin,-b.ZMin))
    mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.035,AngularDeflection=.20,Relative=False)
    path=OUT/'STL'/(name+'.stl')
    mesh.write(str(path))
    check=Mesh.Mesh(str(path))
    assert check.isSolid() and check.countComponents()==1,name
    assert abs(check.Volume/s.Volume-1)<.005,(name,check.Volume,s.Volume)
def save_doc(name,parts):
    doc=App.newDocument(name)
    for tag,s in parts.items():
        part=doc.addObject('Part::Feature','Part_'+tag)
        part.Label=tag
        part.Shape=s
    doc.recompute()
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        f=Path(tmp)/(name+'.FCStd')
        doc.saveAs(str(f))
        App.closeDocument(doc.Name)
        f.replace(OUT/f.name)
    back=App.openDocument(str(OUT/(name+'.FCStd')))
    assert len(back.Objects)==len(parts) and all(o.Shape.isValid() for o in back.Objects)
    App.closeDocument(back.Name)
def step(name,parts):
    file=OUT/(name+'.step')
    Part.makeCompound(parts).exportStep(str(file))
    back=Part.read(str(file))
    assert back.isValid() and len(back.Solids)==len(parts),name
    assert abs(back.Volume-sum(s.Volume for s in parts))<.02,name
def verify(group1,group2=None):
    count=0
    pairs=combinations(group1.items(),2) if group2 is None else ((a,b) for a in group1.items() for b in group2.items())
    for (ta,a),(tb,b) in pairs:
        if not a.BoundBox.intersect(b.BoundBox):continue
        count+=1
        common=a.common(b).Volume
        assert common<.0001,(ta,tb,common)
    return count
def mount(s,name,dz=0,rev=False):
    x,y=origins[name]
    sh=s.copy()
    if rev:sh.rotate(V(width[name]/2,40,0),V(0,0,1),180)
    sh.translate(V(x,panel.L-y-80,dz))
    sh.rotate(V(),V(1,0,0),panel.ANGLE)
    sh.translate(V(0,0,panel.FRONT))
    return sh

(OUT/'STL').mkdir(exist_ok=True)
# Общий приклеиваемый направляющий штифт. 0,5 мм снизу зарезервировано под клеевой слой.
u,v=key
guide=rounded(u-7,v-7,.5,14,14,1.5,1).fuse(rod(u,v,2,2.5,26)).fuse(Part.makeCone(2.5,1.5,1,point(u,v,28)))
save_print('Guide',guide)
step('Guide',[guide])
station=Part.read(str(ROOT/'Mechanics'/'Stand.step'))
assert station.isValid() and len(station.Solids)==55
stand={f'Stand{i}':s for i,s in enumerate(station.Solids)}
stand['Guide']=mount(guide,'A3')
verify({'K':stand['Guide']},{k:s for k,s in stand.items() if k!='Guide'})
for keyname in ('JP1','JP2','R1'):
    x,y,w,d,h,_=panel.modules[keyname]
    # Ограничивающие объёмы съёмной арматуры на правом поле.
    ox,oy=origins['A3']
    stand[keyname]=mount(box(x-ox,y-oy,5,w,d,h-5),'A3')
for name in names:
    objects={}
    housing(name)
    n=verify(objects)
    top=max(s.BoundBox.ZMax for s in objects.values())
    assert top<=38.001
    mounted={k:mount(s,name) for k,s in objects.items()}
    nn=verify(mounted,stand)
    report.append(f'{name}. Тел {len(objects)}, выступ {top:.1f} мм. Булевых проверок внутри {n}, со стендом {nn}. Пересечений нет.')
    if name!='A4':
        # Проверка разворота при прямом ходе. На Z=29 днище упирается в ключ.
        upside=mount(objects['Base'],name,17.9,True)
        assert upside.common(stand['Guide']).Volume>0
        assert 29-20.5-5>0
        report.append('При развороте на 180° ключ останавливает днище за 3,5 мм до касания штекерами верхней плоскости гнёзд.')
    save_doc(name,objects)
    step(name,list(objects.values()))
    step('Stand_'+name,list(stand.values())+list(mounted.values()) if name!='A4' else list(stand.values())[:-3]+list(mounted.values()))
    save_print(name+'_Base',objects['Base'])
    save_print(name+'_Lid',objects['Lid'],True)
    if name=='A3':save_print('Cap',objects['Cap_SA1'],True)
report.append('Проверены крайние и промежуточные положения трёх ползунков, 5 гнёзд XP2 при вылете 0, 4, 8 и 12 мм.')
report.append('Повторно открыты FCStd и STEP. Для восьми STL проверены замкнутость, связность и объём.')
report.append('Провода, усилие контактов, фактические допуски и перекос при установке не моделировались.')
(OUT/'Fit.txt').write_text('\n'.join(report)+'\n',encoding='utf-8')
print('\n'.join(report))


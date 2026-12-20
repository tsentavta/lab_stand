"""Габаритный заменитель вертикального JST B3P-VH. Начало в центре вывода 1."""
from pathlib import Path
import FreeCAD as App
import Part
V=App.Vector
def box(x,y,z,w,d,h):
    return Part.makeBox(w,d,h,V(x,y,z))
# Чертёж JST VH, стр. 3. Шаг, внешние размеры и высота штырей,
# корпус и фиксатор упрощены. Ось Y в локальной STEP-модели направлена назад.
body=box(-1.95,-4.8,0,11.82,6.8,3.0)
wall=box(-.75,2,0,9.42,1.65,10.9)
tip=box(-.75,1.5,9.5,9.42,.5,1.05)
body=body.fuse(wall).fuse(tip).removeSplitter()
parts=[]
for x in [0,3.96,7.92]:
    pin=box(x-.57,-.57,-3.7,1.14,1.14,14.6)
    body=body.cut(pin)
    parts.append(pin)
parts.append(body)
a=Part.makeCompound(parts)
assert a.isValid()
a.exportStep(str(Path(__file__).resolve().parents[1]/'PCB1'/'B3P-VH.step'))
print(a.BoundBox)

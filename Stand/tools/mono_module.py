"""Упрощённый STEP дисплея Waveshare D. База в центре активной области на поверхности Mono."""
from pathlib import Path
import FreeCAD as App
import Part,re
V=App.Vector
target=Path(__file__).resolve().parents[1]/'Mono'/'OLED_D.step'
parts=[]
colors=[]
def add(s,col):
    if s.BoundBox.ZMin>8:s.translate(V(0,0,29))
    assert s.isValid()
    parts.append(s)
    colors.append(col)
def box(x,y,z,w,d,h):return Part.makeBox(w,d,h,V(x,y,z))
def cylinder(x,y,z,r,h):return Part.makeCylinder(r,h,V(x,y,z))
def roundbox(x,y,z,w,d,h,r):
    a=box(x,y,z,w,d,h)
    return a.makeFillet(r,[e for e in a.Edges if e.BoundBox.ZLength>h-.01])
# Смещение активной области от верхнего края оценено по размерному чертежу.
# Высоты стека являются принятыми размерами для примерки.
board=roundbox(-13,-14.6,11,26,26,1.2,1.65)
for x in (-11.2,11.2):
    for y in (9.2,-12.7):
        board=board.cut(cylinder(x,y,10.9,1.25,1.4))
    add(cylinder(x,-12.7,0,2.1,40).cut(cylinder(x,-12.7,-.1,1.1,40.2)),'white')
    add(cylinder(x,-12.7,12.2,1.9,1.25).cut(box(x-2,-12.95,12.95,4,.5,.55)),'tin')
add(board,'blue')
add(box(-8.89,7.93,0,17.78,2.54,8.5),'graphite')
add(box(-8.89,7.93,8.5,17.78,2.54,2.5),'black')
for i in range(-3,4):
    # Габарит изолированных удлинителей между гнездом и индикатором.
    parts.append(cylinder(2.54*i,9.2,8.5,.75,29))
    colors.append('graphite')
    add(box(2.54*i-.32,8.88,-3.15,.64,.64,3.15),'tin')
    add(cylinder(2.54*i,9.2,12.2,.69,.44),'tin')
add(roundbox(-12.35,-9.65,12.2,24.7,16.6,2.2,.35),'black')
add(box(-10.87,-5.59,14.4,21.74,11.18,.1),'glass')
add(box(-4.25,-14.68,12.2,8.5,5.03,.22),'flex')
for i in range(-8,9):add(box(i*.46-.08,-14.48,12.42,.16,4.62,.03),'gold')
add(box(-6.4,-6.6,9.6,12.8,6.8,1.4),'graphite')


solid=Part.makeCompound(parts)
solid.exportStep(str(target))
# Цвета привязываются к телам STEP. Геометрия из OpenCascade остаётся без изменений.
palette={'tin':(.73,.75,.76),'gold':(.87,.66,.25),'graphite':(.18,.18,.2),'black':(.09,.09,.12),
         'blue':(.045,.215,.39),'glass':(.09,.115,.20),'flex':(.58,.30,.06),'red':(.94,.14,.10),'green':(.24,.72,.45),'white':(.93,.93,.89)}
s=target.read_text('ascii')
ids=re.findall(r'#(\d+) = MANIFOLD_SOLID_BREP',s)
ctx=re.findall(r'#(\d+) = \( GEOMETRIC_REPRESENTATION_CONTEXT',s)
assert len(ids)==len(colors)
if ctx:
    lines=[]
    index=max(map(int,re.findall(r'#(\d+) = ',s)))+1
    def out(content):
        global index
        lines.append(f'#{index} = {content};')
        index+=1
        return '#'+str(index-1)
    styles={}
    for name,(r,g,b) in palette.items():
        rgb=out(f"COLOUR_RGB('',{r},{g},{b})")
        fill=out(f"FILL_AREA_STYLE_COLOUR('',{rgb})")
        fa=out(f"FILL_AREA_STYLE('',({fill}))")
        sf=out(f"SURFACE_STYLE_FILL_AREA({fa})")
        side=out(f"SURFACE_SIDE_STYLE('',({sf}))")
        usage=out(f"SURFACE_STYLE_USAGE(.BOTH.,{side})")
        styles[name]=out(f"PRESENTATION_STYLE_ASSIGNMENT(({usage}))")
    styled=[out(f"STYLED_ITEM('',({styles[c]}),#{i})") for i,c in zip(ids,colors)]
    out("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',("+',\n'.join(styled)+"),#"+ctx[0]+")")
    target.write_text(s.replace('ENDSEC;\nEND-ISO-10303-21;', '\n'.join(lines)+'\nENDSEC;\nEND-ISO-10303-21;'),encoding='ascii')
back=Part.read(str(target))
assert len(back.Solids)==len(parts) and back.isValid()
print(len(parts),'solids',back.BoundBox)

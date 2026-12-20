"""Габаритная модель MB1136 со ST-LINK и парой гнёзд 2 × 19. FreeCAD 1.1."""
from pathlib import Path
import FreeCAD as App
import Part,re
V=App.Vector
target=Path(__file__).resolve().parents[1]/'PCB2'/'MB1136.step'
parts=[]
colors=[]
def add(s,col):
    assert s.isValid()
    parts.append(s)
    colors.append(col)
def box(x,y,z,w,d,h):
    return Part.makeBox(w,d,h,V(x,-y-d,z))
def cyl(x,y,z,r,h):return Part.makeCylinder(r,h,V(x,-y,z))
# Начало у заднего левого угла M1, вид на лицевую сторону. Плата поднята на гнёздах и проставках штырей.
pcb=box(0,0,11,70,82.5,1.6)
for x,y in [(10.87,27.88),(59.13,29.16),(10.87,47.0),(43.89,79.96)]:
    if y!=47:pcb=pcb.cut(cyl(x,y,10,1.55,4))
for x in [3.25,64.21]:
    add(box(x-1.27,30.43,0,5.08,48.26,8.5),'graphite')
    add(box(x-1.27,30.43,8.5,5.08,48.26,2.5),'black')
    add(box(x-1.27,30.43,12.6,5.08,48.26,2.5),'black')
    for i in range(38):
        u,v=x+(i%2)*2.54,31.70+(i//2)*2.54
        add(box(u-.32,v-.32,15.1,.64,.64,5.5),'gold')
        add(box(u-.32,v-.32,-3.15,.64,.64,3.15),'tin')
add(pcb,'white')
for x,y,n in [(10.87,41.86,8),(10.87,67.26,6),(59.13,32.72,10),(59.13,59.64,8)]:
    s=box(x-1.27,y-1.27,12.6,2.54,2.54*n,8.5)
    for i in range(n):
        s=s.cut(box(x-.55,y+i*2.54-.55,19.1,1.1,1.1,2.1))
    add(s,'black')
# Разъём CN1, компоненты и кнопки показаны упрощённо, без модели ответной части кабеля.
add(box(43,-1.5,12.6,8.1,9.4,4.2).cut(box(43.45,-1.6,13,7.2,6.2,3.4)),'tin')
add(box(44.45,-1,14.2,5,6,1.1),'graphite')
add(box(27.6,11.6,12.6,7.1,7.1,1.55),'black')
u=box(29.4,50.3,12.6,10.8,10.8,1.6)
u.rotate(V(34.8,-55.7,12.6),V(0,0,1),45)
add(u,'graphite')
for x,c in [(23,'blue'),(47,'black')]:
    add(box(x-3.1,28.4,12.6,6.2,6.2,3.6),'tin')
    add(cyl(x,31.5,16.2,1.75,2.7),c)
for x,y,w,d in [(7,6,2.54,15.24),(13,8,5.08,5.08),(36,1,2.54,5.08),(40,33.7,7.62,2.54),(27.2,37,2.54,5.08)]:
    add(box(x,y,12.6,w,d,8.8),'graphite')
for x,y in [(3.25,3.8),(66.75,3.8)]:
    add(box(x-1.27,y-1.27,12.6,2.54,5.08,3.5),'black')
    add(box(x-1.27,y-1.27,4,2.54,5.08,7),'graphite')
for x,y,c in [(35,34,'green'),(41,8,'red'),(25,37,'red')]:
    add(box(x,y,12.6,1.8,1.2,.9),c)
solid=Part.makeCompound(parts)
solid.exportStep(str(target))
# Цвета привязываются к телам STEP. Геометрия из OpenCascade остаётся без изменений.
palette={'tin':(.73,.75,.76),'gold':(.87,.66,.25),'graphite':(.18,.18,.2),'black':(.09,.09,.12),
         'blue':(.12,.36,.92),'red':(.94,.14,.10),'green':(.24,.72,.45),'white':(.93,.93,.89)}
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


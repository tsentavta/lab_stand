"""Общие графические примитивы листов KiCad. Координаты в шагах 1,27 мм."""
from pathlib import Path
import json,uuid
root=Path(__file__).resolve().parents[1]
sheet,lib,pins=[],{},{}
put=sheet.append
navy,blue,muted,orange='27 62 91','18 104 131','63 85 105','162 75 13'
counter=0
def uid():
    global counter
    counter+=1
    return str(uuid.uuid5(uuid.NAMESPACE_URL,f"stand-01/{counter}"))
doc=uid()
def q(s):return json.dumps(s,ensure_ascii=False)
def xy(x,y):return f'{x*1.27:.4f} {y*1.27:.4f}'
def font(s=1.55,a='',c='',b=False,h=False):
    return (f'(effects (font (size {s} {s})'+(' (bold yes)' if b else '')
        +(f' (color {c} 1)' if c else '')+')'+(f' (justify {a})' if a else '')+(' (hide yes)' if h else '')+')')
def prop(n,v,x,y,h=False,a=''):
    return f'(property {q(n)} {q(v)} (at {xy(x,y)} 0) {font(1.84,a,h=h)})'
def text(x,y,t,s=1.92,c=muted,b=False,a='left'):
    put(f'(text {q(t)} (exclude_from_sim no) (at {xy(x,y)} 0) {font(s,a,c,b)} (uuid "{uid()}"))')
def line(x,y,x2,y2,c=blue,w=.25):
    put(f'(polyline (pts (xy {xy(x,y)}) (xy {xy(x2,y2)})) (stroke (width {w}) (type solid) (color {c} 1)) (fill (type none)) (uuid "{uid()}"))')
def panel(x,x2,y,y2,num,title):
    line(x,y,x2,y,navy,.46)
    line(x,y,x,y+7,blue,1)
    text(x+3,y+4.4,num,2.1,blue,True)
    text(x+12,y+4.4,title,2.1,navy,True)
    line(x,y2,x2,y2,'157 178 189',.23)
def wire(*pts):
    for a,b in zip(pts,pts[1:]):
        assert a!=b and (a[0]==b[0] or a[1]==b[1])
        put(f'(wire (pts (xy {xy(*a)}) (xy {xy(*b)})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
def dot(x,y):
    put(f'(junction (at {xy(x,y)}) (diameter 0.9) (color 0 0 0 0) (uuid "{uid()}"))')
def label(x,y,n):
    put(f'(label {q(n)} (at {xy(x,y)} 0) {font(1.8,"left bottom")} (uuid "{uid()}"))')
def path(*pts):
    return '(polyline (pts '+ ' '.join(f'(xy {xy(x,-y)})' for x,y in pts)+') (stroke (width 0.27) (type default)) (fill (type none)))'
def circ(x,y,r):
    return f'(circle (center {xy(x,-y)}) (radius {r*1.27}) (stroke (width 0.28) (type default)) (fill (type none)))'
def st(x,y,s,sz=1.7):
    return f'(text {q(s)} (at {xy(x,-y)} 0) {font(sz)})'
def sym(name,ref,g,contacts):
    pins[name]=contacts
    ps=''
    for i,(pin,x,y,ang,length) in enumerate(contacts,1):
        ps+=f'(pin passive line (at {xy(x,-y)} {ang}) (length {length*1.27:.4f}) (name {q(pin)} {font(1.27)}) (number "{i}" {font(1.27)}))\n'
    lib[name]=(f'(symbol "{name}" (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) '
        '(exclude_from_sim no) (in_bom no) (on_board no)\n'
        +prop("Reference",ref,0,-7)+prop("Value",name,0,7,True)
        +f'\n(symbol "{name}_0_1" {g})\n(symbol "{name}_1_1" {ps}))')
def place(name,ref,x,y,val,rx,ry,model='',vx=None,vy=None,a=''):
    skip='no' if model else 'yes'
    ps=prop('Reference',ref,rx,ry,a=a)+prop('Value',val,vx or x,vy or y,vx==None,a)
    if model:
        typ,body=model.split(' ',1)
        ps+=prop("Sim.Device","SPICE",x,y,True)
        ps+=prop("Sim.Params",f'type="{typ}" model="{body}" lib=""',x,y,True)
        ps+=prop("Sim.Pins",' '.join(f'{i}={i}' for i in range(1,len(pins[name])+1)),x,y,True)
    pp=''.join(f'(pin "{i}" (uuid "{uid()}"))' for i in range(1,len(pins[name])+1))
    put(f'(symbol (lib_id "Stand:{name}") (at {xy(x,y)} 0) (unit 1) '
        f'(exclude_from_sim {skip}) (in_bom no) (on_board no) (dnp no) (uuid "{uid()}")\n'
        f'{ps}\n{pp}\n(instances (project "Stand" (path "/{doc}" (reference "{ref}") (unit 1)))))')


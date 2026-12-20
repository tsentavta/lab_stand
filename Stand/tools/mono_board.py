"""Единая плата. Координаты со стороны монтажа, от левого верхнего угла в мм."""
import sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mono_project import *
import os
libs=Path(os.environ['KICAD10_FOOTPRINT_DIR'])
W,H=412,204
import pcbnew as k
from math import hypot
mm=k.FromMM
def vec(x,y):return k.VECTOR2I(mm(x),mm(y))
def pt(x,y):return vec(30+x,50+y)
F,B,S=k.F_Cu,k.B_Cu,k.F_SilkS
board=k.BOARD()
board.SetCopperLayerCount(4)
settings=board.GetDesignSettings()
settings.SetBoardThickness(mm(1.6))
settings.SetAuxOrigin(pt(0,H))
title=board.GetTitleBlock()
title.SetTitle('MONO    /    Laboratory stand')
title.SetRevision('15')
title.SetCompany('Laboratory stand')
tree=ET.parse(dest/'Mono.xml')
parts={a.get('ref'):a for a in tree.findall('components/comp') if a.get('ref') not in ports}
schem=(dest/'Mono.kicad_sch').read_text(encoding='utf8')
uid=re.search(r'\(uuid "([^"]+)"',schem).group(1)
nets={}
pins={}
for net in tree.findall('nets/net'):
    name=net.get('name')
    netobj=k.NETINFO_ITEM(board,name)
    board.Add(netobj)
    nets[name]=netobj
    for n in net:pins[n.get('ref'),n.get('pin')]=name,n.get('pinfunction',''),n.get('pintype','passive')
pads={}
devices={}
def fp(ref):return parts[ref].findtext('footprint') if ref in parts else 'MountingHole:MountingHole_3.2mm_M3'
def put(ref,x,y,rot=0,label=None):
    assert ref not in devices
    lib,model=fp(ref).split(':')
    f=k.FootprintLoad(str((dest if lib in {"PCB2","PCB3","Mono"} else libs)/(lib+'.pretty')),model)
    f.SetFPIDAsString(fp(ref))
    if ref in ('J106','J108'):f.Models()[0].m_Filename='${KIPRJMOD}/B3P-VH.step'
    f.SetReference(ref)
    f.SetPosition(pt(x,y))
    f.SetOrientationDegrees(rot)
    f.Value().SetVisible(False)
    if ref not in parts:
        assert ref.startswith('H')
        f.SetAttributes(f.GetAttributes()|k.FP_BOARD_ONLY|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES)
        f.SetValue('M3')
        f.Reference().SetVisible(False)
    else:
        c=parts[ref]
        f.SetValue(c.findtext('value'))
        f.SetField('Описание',c.findtext("fields/field[@name='Описание']"))
        f.GetField('Описание').SetVisible(False)
        f.GetField('Описание').SetPosition(pt(x,y))
        field='В исходной схеме'
        val=c.findtext(f"fields/field[@name='{field}']")
        if val:
            f.SetField(field,val)
            f.GetField(field).SetVisible(False)
            f.GetField(field).SetPosition(pt(x,y))
        f.SetPath(k.KIID_PATH('/'+uid+c.find('sheetpath').get('tstamps')+c.findtext('tstamps').strip()))
    board.Add(f)
    if ref.startswith('DS'):f.Flip(pt(x,y),k.FLIP_DIRECTION_LEFT_RIGHT)
    devices[ref]=f
    if label:
        dx,dy,*angle=label
        r=f.Reference()
        r.SetTextSize(vec(.84,.84))
        r.SetTextThickness(mm(.14))
        r.SetTextAngleDegrees(angle[0] if angle else 0)
        r.SetPosition(pt(x+dx,y+dy))
        r.SetVisible(True)
    for pad in f.Pads():
        num=pad.GetNumber()
        if not num:continue
        name,func,typ=pins[ref,num]
        pad.SetNet(nets[name])
        pad.SetPinFunction(func)
        pad.SetPinType(typ)
        p=pad.GetPosition()
        tag=ref+'.'+num
        if tag in pads:tag+='T'
        pads[tag]=((round(p.x/1e6-30,5),round(p.y/1e6-50,5)),name)
def line(a,b,layer=S,width=.17):
    sh=k.PCB_SHAPE(board)
    sh.SetShape(k.SHAPE_T_SEGMENT)
    sh.SetStart(pt(*a))
    sh.SetEnd(pt(*b))
    sh.SetWidth(mm(width))
    sh.SetLayer(layer)
    board.Add(sh)
def txt(x,y,t,h=1,thick=.16,layer=S):
    a=k.PCB_TEXT(board)
    a.SetLayer(layer)
    if layer==k.B_SilkS:a.SetMirrored(True)
    a.SetText(t)
    a.SetTextSize(vec(h,h))
    a.SetTextThickness(mm(thick))
    a.SetPosition(pt(x,y))
    board.Add(a)
def zone(name,layer,rect,priority=0,gap=.25,solid=False):
    if len(rect)==4 and isinstance(rect[0],(int,float)):
        x1,y1,x2,y2=rect
        rect=[(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
    z=k.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(nets[name])
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(mm(gap))
    z.SetMinThickness(mm(.22))
    z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetThermalReliefGap(mm(.3))
    z.SetThermalReliefSpokeWidth(mm(.4))
    z.SetPadConnection(k.ZONE_CONNECTION_FULL if solid else k.ZONE_CONNECTION_THT_THERMAL)
    chain=k.SHAPE_LINE_CHAIN()
    for x,y in rect:chain.Append(pt(x,y))
    chain.SetClosed(True)
    z.AddPolygon(chain)
    board.Add(z)
def via(name,x,y,d=.65,drill=.30):
    v=k.PCB_VIA(board)
    v.SetNet(nets[name])
    v.SetPosition(pt(x,y))
    v.SetWidth(mm(d))
    v.SetDrill(mm(drill))
    v.SetLayerPair(F,B)
    board.Add(v)
def path(net,layer,w,*points):
    for a,b in zip(points,points[1:]):
        if hypot(a[0]-b[0],a[1]-b[1])<.00001:continue
        seg=k.PCB_TRACK(board)
        seg.SetStart(pt(*a))
        seg.SetEnd(pt(*b))
        seg.SetWidth(mm(w))
        seg.SetLayer(layer)
        seg.SetNet(nets[net])
        board.Add(seg)


def pn(r,n):return r+'.'+str(n)
def xy(s):return pads[s][0] if isinstance(s,str) else s
def wire(*points,w=.25,l=F,net=None,late=False):
    # Сначала диагональ или сначала прямой участок. Все координаты отсчитываются от левого верхнего угла.
    for a in points:
        if not isinstance(a,str):continue
        if net is None:net=pads[a][1]
        assert net==pads[a][1],(net,points,a,pads[a])
    seq=[xy(points[0])]
    for b in points[1:]:
        x,y=seq[-1]
        X,Y=xy(b)
        dx,dy=X-x,Y-y
        d=min(abs(dx),abs(dy))
        if d>.00001 and abs(abs(dx)-abs(dy))>.00001:
            sx,sy=(d if dx>0 else -d),(d if dy>0 else -d)
            seq.append((X-sx,Y-sy) if late else (x+sx,y+sy))
        seq.append((X,Y))
    path(net,l,w,*seq)

def import_section(i,x0,y0,left):
    # Переносим локальную трассировку без изменения геометрии, определяя новые
    # имена цепей по выводам. Это различает одноимённые REF1 и REF2 двух листов.
    old=k.LoadBoard(str(src(i)/f'PCB{i}.kicad_pcb'))
    delta=vec(x0+30-left,y0)
    rename={}
    for n in xml(i).findall('nets/net'):
        names={pins[p.get('ref'),p.get('pin')][0] for p in n}
        assert len(names)==1
        rename[n.get('name')]=names.pop()
    for f in old.GetFootprints():
        ref=f.GetReference()
        if ref.startswith('H'):continue
        pos=f.GetPosition()
        r=f.Reference()
        d=r.GetPosition()-pos
        put(ref,x0+pos.x/1e6-left,y0+pos.y/1e6-50,f.GetOrientationDegrees(),
            (d.x/1e6,d.y/1e6,r.GetTextAngleDegrees()))
    for a in [*old.GetTracks(),*old.Zones(),*old.GetDrawings()]:
        if a.GetLayer()==k.Edge_Cuts:continue
        if isinstance(a,k.PCB_TRACK) and a.GetNetname()=='/DC' and a.GetStart().x>=mm(234.15):continue
        raw=k.Cast_to_BOARD_ITEM(a.Clone())
        b=getattr(k,'Cast_to_'+type(a).__name__)(raw)
        raw.thisown=False
        b.SetParent(board)
        if hasattr(a,'GetNetname') and a.GetNetname():
            name=rename[a.GetNetname()]
            if isinstance(a,k.ZONE) and name in ('DGND','3V3'):continue
            b.SetNet(nets[name])
        if isinstance(a,k.PCB_TEXT):
            t=b.GetText().replace('PCB1','E1+2').replace('PCB2','MCU').replace('REV 11','REV 15').replace('REV 12','REV 15').replace('/    12','/    15').replace('/   11','/   15')
            b.SetText(t)
        b.Move(delta)
        board.Add(b)

for a,b in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
    line(a,b,k.Edge_Cuts,.05)
import_section(1,5,57,60)
import_section(2,177,57,30)
L1,L2=k.In1_Cu,k.In2_Cu
# Единая земля только у цифровой части. Преобразователи и оба источника
# не получают сквозного полигона под изоляционным промежутком.
digital=[(1,1),(411,1),(411,162),(308.5,162),(308.5,84.5),(178,84.5),(178,41),(1,41)]
zone('DGND',L1,digital)
zone('3V3',L2,digital)
for j,(x,y) in enumerate([(x,y) for y in [51,188] for x in [9,122,207,306,385]],1):
    put('H'+str(j),x,y)
centers=[386,280,174,68]
for i,(x,name) in enumerate(zip(centers,['V1','V2','A1','A2']),1):
    ds='DS'+str(i)
    cap='C'+str(i+2)
    put(ds,x,20,0,(0,-15))
    put(cap,x-6.35,5.75,0,(-4.8,0))
    txt(x-21,19,name,2.4,.38)
    txt(x-21,24,'DS'+str(i),1,.16)
    txt(x,23,'OLED  /  B.Cu',1.18,.19)
    for pin in [1,2]:wire(pn(ds,pin),pn(cap,pin),w=.42,l=F,late=True)
    wire(ds+'.3',(x-2.54,2.6),w=.25)
    wire(ds+'.4',(x,13.05),w=.25)
    for p,py in [(6,16),(7,18.75),(5,21.5+(i-1)*2.05)]:
        pin=pn(ds,p)
        px=xy(pin)[0]
        wire(pin,(px,py),w=.25,l=B)
        via(pads[pin][1],px,py)

def connector(j,x,y,t):
    ref='J'+str(j)
    mid=(sum(1 for r,p in pins if r==ref)-1)*1.25
    put(ref,x,y,0,(mid,-5.45))
    txt(x+mid,y+5.25,t,1,.16)
    txt(x+mid,y-3.5,ref+'   '+t,.94,.16,k.B_SilkS)
connector(501,64,178,'S1   +/-')
connector(502,86,178,'S4   G / S')
connector(506,107,178,'S2   RANGE')
connector(505,136.5,178,'S2   E2')
connector(510,169,178,'X1 - X3')
connector(507,216,178,'S3   V2')
connector(508,247,178,'S3   PARK')
connector(511,270,178,'X10 - X14')
connector(512,286,178,'X15 - X20')
connector(503,326.5,178,'S1   NEG')
connector(504,343,178,'S4   MODE')
put('R6',93.5,192,0,(5.08,-3.3))
put('R5',254.5,192,0,(5.08,-3.3))

# Подвод DC уходит на B.Cu, освобождая правую сторону J308 для восьми линий.
wire((381.15,125.99),(391,125.99),(394.5,122.49),net='DC',w=.23)
via('DC',394.5,122.49)
wire((394.5,122.49),(394.5,114.21),(393,112.71),(389.77,112.71),'J308.5',l=B,w=.23)
# Поперечная шина идёт над DGND, вертикальный участок проходит на B.Cu.
# Две одинаковые последовательности переходов позволяют не разрывать опорные слои.
for j,(dx,y) in enumerate([(0,13.05),(-2.54,2.6),(5.08,16),(7.62,18.75),
                           (2.54,21.5),(2.54,23.55),(2.54,25.6),(2.54,27.65)]):
    pin='J308.'+str(j+3)
    net=pads[pin][1]
    u=400.4+j*1.32
    nodes=[(x+dx,y) for x in reversed(centers) if j<4 or x==centers[j-4]]
    wire(*nodes,(u,y),net=net)
    via(net,u,y)
    via(net,u,91)
    wire((u,y),(u,91),l=B,net=net)
    y0=xy(pin)[1]-(1.27 if j%2==0 else 0)
    wire(pin,(394,y0),(u,y0-(u-394)),(u,91),w=.23)

# В цепи RANGE обратный провод идёт до J104.2, минуя J103.2.
wire('J104.1',(98,145),(95.5,147.5),(95.5,158),(107,169.5),'J506.1',l=L1,w=.36)
wire('J104.2',(100.5,145),(98,147.5),(98,158),(109.5,169.5),'J506.2','J506.3',l=L1,w=.36)
wire('J102.1','J501.2','J501.1',w=.55)
wire('J102.2','J501.4','J501.3',w=.55,late=True)
wire('J102.1',(66.5,164),(68.5,166),(192,166),(193,165),l=L2,w=.32)
via('E1_P',193,165)
wire('J303.1',(193,165),w=.32)
wire('J102.2',(71.58,164),(74.58,167),(195.08,167),(198.08,164),'J303.2',l=B,w=.32)
wire('J103.1','J505.5',w=.56)
wire('J103.2','J505.6',w=.56,late=True)
wire('J103.2',(151.58,168),(154.58,171),(277.35,171),(280.35,168),'J307.1',l=L1,w=.5)
wire('R5.2',(264.66,171),l=L1,w=.4)
wire('J501.5',(76.5,175.5),(83.5,175.5),'J502.1',w=.4)
wire('J501.6',(79,180.5),(86,180.5),'J502.2',w=.4)
wire('J502.3',(91,196),(94,199),(166,199),(169,196),'J510.1',l=L1,w=.4)
wire('J502.5','J502.4','R6.1',w=.4)
wire('J502.6',(98.5,187),'R6.2',(103.66,195),(105.66,197),(214,197),(216,195),'J507.1',w=.48)
for n in ['J505.1','J510.3']:
    wire(n,(xy(n)[0],197),w=.48)
wire('J305.2',(266.1,171),(263.1,174),(174.5,174),'J510.2',l=L2,w=.54)
wire('J305.1',(268.6,165),l=F,w=.5)
via('F_P',268.6,165)
wire((268.6,165),(268.6,180),(263.6,185),(141,185),'J505.2',w=.5,late=True,l=L2)
wire('J507.2',(218.5,185),l=L2,w=.5)
wire('J508.2','J508.1',(247,185),l=L2,w=.5)
wire('J505.3','J505.4',(144,185),(280,185),'J511.5',l=B,w=.5)
wire('J507.3','J507.4',(223.5,185),l=B,w=.5)
wire('J505.7','J505.8',(154,190),l=F,w=.5)
via('/Switching/D_N',154,190)
wire((154,190),(154,194),(156,196),(296.5,196),(298.5,194),'J512.6',l=B,w=.5)
wire('J304.1','J507.7',l=B,w=.36)
wire('J304.2','J507.8',l=B,w=.36,late=True)
wire('J306.1',(294.6,163),(271,163),'J511.1',l=B,w=.5)
wire('J511.2','J511.3','J511.4',w=.5)
wire('J306.2',(292.1,165),(290.1,167),(228,167),(226,169),'J507.5','J507.6',w=.5)
wire('J508.3',(252,167),w=.48)
wire('J512.2','J512.1',(286,167),w=.5)
wire('J512.3','J512.4','J512.5',w=.5)
wire('J508.4','R5.1',w=.4)
wire('J302.1','J503.1',(328.5,180),(341,180),'J504.1',w=.4)
wire('J302.2',(324,170),'J503.2',w=.35,l=B)
wire('J302.3',(321.5,169),(325,172.5),(342,172.5),'J504.2',w=.35,l=L1,late=True)
wire('J302.4',(319,165),(324,170),(344,170),'J504.3',w=.35,l=L2,late=True)


txt(43,48.5,'MONO    /    LAB STAND',2.55,.39)
txt(43,54,'REV 15     +5V DC     TP = NO FIT',1.14,.19)
txt(153,50,'E1   +   E2',2.35,.35)
txt(255,50,'ISOLATED METERS',2.35,.35)
txt(347,50,'STM32',2.35,.35)
txt(35,177,'SWITCHING',2.1,.34)
txt(35,182,'S1      S2 - S4      X1 - X20',1,.16)
txt(361,193,'MONO   /   15',2.6,.4)
txt(361,198,'TP    J102 - J104     J302 - J308',1.03,.17)
txt(204,45,'LAB STAND      /      REV 15      /      DISPLAY SIDE',2,.33,k.B_SilkS)
for x,t in zip(centers,['V1','V2','A1','A2']):
    txt(x-26,20,t,2.6,.4,k.B_SilkS)
assert set(parts)=={r for r in devices if not r.startswith('H')},set(parts)-set(devices)
assert all(r+'.'+p in pads for r,p in pins if r not in ports)
out=dest/'Mono.kicad_pcb'
k.SaveBoard(str(out),board,True)
write(out,read(out).replace('(paper "A4")','(paper "A2")'))
print(len(devices),'positions',len(pads),'pads',len(board.GetTracks()),'tracks and vias')

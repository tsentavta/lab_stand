"""Единая плата. Координаты со стороны монтажа, от левого верхнего угла в мм."""
import sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from compact_project import *
import os
libs=Path(os.environ['KICAD10_FOOTPRINT_DIR'])
W,H=300,180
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
title.SetTitle('COMPACT    /    Laboratory stand')
title.SetRevision('16')
title.SetCompany('Laboratory stand')
tree=ET.parse(dest/'Compact.xml')
parts={a.get('ref'):a for a in tree.findall('components/comp') if a.get('ref') not in ports}
schem=(dest/'Compact.kicad_sch').read_text(encoding='utf8')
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
    f=k.FootprintLoad(str((dest if lib in {"PCB2","Mono"} else libs)/(lib+'.pretty')),model)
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
            if a.GetPosition().y>mm(138) and (a.GetPosition().x>mm(185) or a.GetText()=='MODE'):continue
            t=b.GetText().replace('PCB1','E1+2').replace('PCB2','MCU').replace('REV 11','REV 16').replace('REV 12','REV 16').replace('/    12','/    16').replace('/   11','/   16')
            b.SetText(t)
        b.Move(delta)
        board.Add(b)

for a,b in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
    line(a,b,k.Edge_Cuts,.05)
L1,L2=k.In1_Cu,k.In2_Cu
import_section(2,0,0,30)
def power():
    # Второй канал повёрнут по часовой стрелке. Ввод, ключ и питание
    # первичных обмоток проложены заново вдоль правой кромки.
    old=k.LoadBoard(str(src(1)/'PCB1.kicad_pcb'))
    def position(v):
        x,y=v.x/1e6-60,v.y/1e6-50
        return (219+x,y) if x<80 else (300-y,102+x-80)
    for f in old.GetFootprints():
        ref=f.GetReference()
        if ref.startswith('H') or ref in ['J101','Q1']:continue
        pos=f.GetPosition()
        turn=pos.x>mm(140)
        d=f.Reference().GetPosition()-pos
        dx,dy=d.x/1e6,d.y/1e6
        if turn:dx,dy=-dy,dx
        angle=-90 if turn else 0
        put(ref,*position(pos),f.GetOrientationDegrees()+angle,
            (dx,dy,f.Reference().GetTextAngleDegrees()+angle))
    rename={n.get('name'):pins[n[0].get('ref'),n[0].get('pin')][0] for n in xml(1).findall('nets/net')}
    for a in old.GetTracks():
        oldname=a.GetNetname()
        if oldname in ('/P5','/VIN') or oldname=='/P0' and a.GetStart().y<mm(73):continue
        net=rename[oldname]
        if isinstance(a,k.PCB_VIA):via(net,*position(a.GetPosition()),.9,.4)
        else:path(net,a.GetLayer(),a.GetWidth()/1e6,position(a.GetStart()),position(a.GetEnd()))
    put('J101',285.6,8,0,(10.2,0,90))
    put('Q1',281.3,18.5,90,(-4,0))
    zone('/Power/P0',B,[(226,1),(299,1),(299,177),(272,177),(272,113),(295,113),(295,28),(226,28)],gap=.32)
    wire('J101.1','Q1.3',w=1.2)
    wire('Q1.1',(280.35,20.8),(279.5,21.65),(278.4,21.65),w=.5)
    via('/Power/P0',278.4,21.65,.9,.4)
    wire('Q1.2',(282.25,22.5),(280.25,24.5),(277,24.5),'F1.1',w=1.15)
    wire((282.25,22.5),(294.5,22.5),(297.8,25.8),(297.8,121),(292.8,126),'F2.1',w=1.2)
    zone('/Power/L1',B,(225,31.2,291.5,96),gap=.32)
    zone('E1_N',F,[(225,52),(291.5,52),(291.5,96.5),(288,96.5),(288,106),(230,106),(230,96.5),(225,96.5)],gap=.32)
    zone('/Power/L2',B,(204,111.5,268.8,177),gap=.32)
    zone('E2_N',F,[(248,111.5),(248,177),(203.5,177),(203.5,171),(193.5,171),(193.5,113),(203.5,113),(203.5,111.5)],gap=.32)
    zone('Net-(U103-OUT)',F,(246,42.8,259.3,54.2),2,.35,True)
    zone('Net-(U203-OUT)',F,(245.8,129,257.2,142.3),2,.35,True)
    txt(234,10,'E1',2.2,.36)
    txt(234,15,'0 - 10V',1,.16)
    txt(288,14.4,'+5V   0V',.84,.14)
    txt(286,45,'CAL',1.25,.21)
    txt(285,57,'2mA',.96,.16)
    txt(285,70,'CV',1.15,.2)
    txt(240,103.7,'RV102',1,.16)
    txt(263,106,'SW101',1,.16)
    txt(284,97.5,'+      -',1,.16)
    txt(282,114,'E2',2.2,.36)
    txt(255,121,'0 - 10 / 25V',.95,.16)
    txt(254,168,'CAL',1.25,.21)
    txt(243,168,'2mA',1,.16)
    txt(228,168,'CV',1,.16)
    txt(215,118,'RANGE',.92,.16)
    for x,y,name in [(259,55,'E1    /    FLOAT'),(246,160,'E2    /    FLOAT')]:txt(x,y,name,1.35,.2,k.B_SilkS)
    for x0,x1 in [(222,248),(276,292)]:line((x0,29.6),(x1,29.6),S,.23)
    for y0,y1 in [(111,132),(158,178)]:line((270.4,y0),(270.4,y1),S,.23)
power()
digital=[(1,1),(220.8,1),(220.8,109),(211,109),(211,114),(131.5,114),(131.5,27.5),(1,27.5)]
zone('DGND',L1,digital)
zone('3V3',L2,digital)
holes=[(5,5),(132,5),(213,5),(293,31),(5,101),(130,101),(5,174),(130,174),(186,174),(292,174)]
for j,(x,y) in enumerate(holes,1):put('H'+str(j),x,y)
# Четыре одинаковых выхода. Сигналы на проводах разделены резисторами,
# общая шина остаётся внутри цифровой области платы.
wire((204.15,68.99),(213.5,68.99),net='DC',w=.23)
via('DC',213.5,68.99)
wire((213.5,68.99),(217.5,64.99),(217.5,57.21),(216,55.71),(212.77,55.71),'J308.5',l=B,w=.23)
xs=[155.5,170.5,185.5,200.5]
lanes={3:93.75,4:96.25,6:101.25,7:103.75}
for i,(x,ch) in enumerate(zip(xs,channels),1):
    j=jack(i)
    put(j,x,90,-90,(0,20))
    c=f'C{i+2}'
    put(c,x+5.25,91.25,-90,(3.4,0))
    for p in (1,2):wire(pn(j,p),pn(c,p),w=.39)
    txt(x+6,87.45,ch,1.35,.2)
    txt(x+2,112.5,ch,1.12,.18,k.B_SilkS)
    for p in range(3,8):
        y=90+2.5*(p-1)
        r=series(i,p)
        put(r,x+5.25,y,180,(4.15,0))
        wire(pn(j,p),r+'.2',w=.22)
        if p==5:continue
        wire(r+'.1',(x+7.6,lanes[p]),w=.22)
        via(pads[r+'.1'][1],x+7.6,lanes[p])
for a in range(8):
    pin='J308.'+str(a+3)
    name=pads[pin][1]
    u=220.15-.70*a
    y=xy(pin)[1]-(1.27 if a%2==0 else 0)
    wire(pin,(215.1,y),(u,y+u-215.1),w=.21)
    if a<4:
        ly=lanes[[4,3,6,7][a]]
        wire((u,y+u-215.1),(u,ly),net=name,w=.21)
        via(name,u,ly)
        wire((u,ly),*[(x+7.6,ly) for x in reversed(xs)],l=B,w=.23,net=name)
    else:
        py=112.5-(a-4)*1.12
        r=series(a-3,5)
        v=xs[a-4]+9.0
        wire(r+'.1',(v,100),(v,py-1),(v+1,py),(u-6,py),(u,py-6),(u,y+u-215.1),w=.21)
def connector(j,x,y,t):
    ref='J'+str(j)
    mid=(sum(1 for r,p in pins if r==ref)-1)*1.25
    put(ref,x,y,0,(mid,-5.45))
    txt(x+mid,y+5.25,t,1,.16)
    txt(x+mid,y-3.5,ref+'   '+t,.94,.16,k.B_SilkS)

connector(501,21,128,'S1   +/-')
connector(502,45,128,'S4   G / S')
connector(506,173,130,'RANGE')
connector(505,141,130,'S2   E2')
connector(510,70,128,'X1 - X3')
connector(507,86,128,'S3   V2')
connector(508,112,128,'S3   PARK')
connector(511,81,151,'X10 - X14')
connector(512,108,151,'X15 - X20')
put('J503',147.8,109,180,(-1.25,-5))
put('J504',138,109,180,(-2.5,-5))
txt(146.55,113.8,'S1 NEG',.85,.14)
txt(135.5,113.8,'S4 MODE',.85,.14)
wire('J302.2','J503.2',w=.32)
wire('J302.3',(144.5,100),'J504.2',w=.32)
wire('J302.4',(142,100),'J504.3',w=.32)
put('R6',52.5,143,0,(5.08,-3.3))
put('R5',119.5,140,0,(5.08,-3.3))

# Подвод E1 и вход V1. Узкий коридор ниже цифрового полигона.
wire('J102.1',(280.5,106),(278.2,108.3),(217.5,108.3),(207.8,118),(19,118),(16,115),'J303.1',l=B,w=.46)
wire('J102.2',(285.58,106),(282.28,109.3),(218,109.3),(208.3,119),(24,119),(21.08,116.08),'J303.2',l=L1,w=.46)
wire('J501.2','J501.1',(21,118),l=B,w=.48)
wire('J501.4','J501.3',(26,119),l=L1,w=.48)
# Отдельный возврат от J506 к J104.2.
wire('J104.1',(203,115),(192,126),(177,126),'J506.1',l=L2,w=.36)
wire('J104.2',(204,117.5),(194,127.5),(180.5,127.5),'J506.3','J506.2',l=L2,w=.36)
wire('J103.1',(186.5,163.5),(155,132),(151,132),'J505.5',l=F,w=.5)
wire('J103.2',(191.08,168.58),(153.5,131),'J505.6',l=B,w=.5)
wire('J505.6',(153.5,126),(149.5,122),(107,122),(106,121),l=L1,w=.5)
via('E2_N',106,121)
wire('J307.1',(103.35,118.35),(106,121),l=L2,w=.5)
wire('R5.2',(150,140),(153.5,136.5),'J505.6',l=L1,w=.4)
wire('J501.5',(33.5,125.5),(42.5,125.5),'J502.1',w=.4)
wire('J501.6',(36,130.5),(45,130.5),'J502.2',w=.4)
wire('J502.3',(50,132),(52,134),(68,134),(70,132),'J510.1',l=L1,w=.4)
wire('J502.5','J502.4','R6.1',w=.4,l=B)
wire('J502.6',(57.5,137.84),'R6.2',(86,143),'J507.1',w=.44)
wire('J510.3',(75,143),w=.44)
wire('J507.1',(86,132),(89,135),(136,135),(141,130),'J505.1',l=L2,w=.48)

wire('J305.2',(89.1,109),(72.5,125.6),'J510.2',l=L2,w=.48)
wire('J305.1',(91.6,106),l=B,w=.5)
via('F_P',91.6,106)
wire((91.6,106),(91.6,116),(88.5,119.1),'J507.2',l=L2,w=.5)
wire('J507.2',(88.5,132),(90.5,134),(139.5,134),'J505.2',l=L1,w=.48)
wire('J508.2','J508.1',(112,134),l=L1,w=.48)
wire('J505.3','J505.4',(148.5,136),(146.5,138),(93,138),(91,140),'J511.5',l=B,w=.48)
wire('J507.3','J507.4',(93.5,138),l=B,w=.48)
wire('J505.7','J505.8',(158.5,142),(149.5,151),'J512.6',l=L2,w=.5)
wire('J304.1',(54,107),(58,111),(96,111),(101,116),'J507.7',w=.36)
wire('J304.2',(59.08,105.08),(63,109),(96.5,109),(103.5,116),'J507.8',w=.36)
wire('J306.1',(117.6,105),(110.6,112),(84,112),(81,115),l=B,w=.5)
via('KAT',81,115)
wire((81,115),(81,138),net='KAT',l=F,w=.5)
via('KAT',81,138)
wire((81,138),'J511.1',l=B,w=.5)
wire('J511.2','J511.3','J511.4',w=.48)
wire('J306.2',(115.1,113),(108.1,120),w=.45)
via('SENSE',108.1,120)
wire((108.1,120),(100,120),(96,125.5),'J507.5','J507.6',l=B,w=.45)
wire('J508.3',(117,132),(114,135),(102,135),(98.5,131.5),'J507.6',w=.45)
wire('J512.2','J512.1',(108,135),w=.45)
wire('J512.3','J512.4','J512.5',w=.45)
wire('J508.4','R5.1',w=.42)
txt(38,155,'COMPACT   /   16',2.55,.38)
txt(38,161,'LAB STAND    +5V DC',1.22,.19)
txt(38,166,'TP    J102 - J104     J302 - J308',1.02,.16)
txt(93,169,'SWITCHING',2.1,.33)
txt(93,174,'S1      S2 - S4      X1 - X20',1,.16)
txt(158,161,'OLED    /    SPI',1.45,.23)
txt(158,166,'J402   V1      J403   V2',1,.16)
txt(158,170,'J404   A1      J405   A2',1,.16)
txt(158,175,'1  VCC       2  GND',1,.16)
txt(108,164,'COMPACT     /     16      +5V DC',2.1,.32,k.B_SilkS)
txt(108,170,'OLED      1 VCC     2 GND     3 DIN     4 CLK     5 CS     6 DC     7 RES',1.18,.18,k.B_SilkS)

assert set(parts)=={r for r in devices if not r.startswith('H')},set(parts)-set(devices)
assert all(r+'.'+p in pads for r,p in pins if r not in ports)
out=dest/'Compact.kicad_pcb'
k.SaveBoard(str(out),board,True)
write(out,read(out).replace('(paper "A4")','(paper "A2")'))
print(len(devices),'positions',len(pads),'pads',len(board.GetTracks()),'tracks and vias')

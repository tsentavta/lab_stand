"""PCB4, KiCad 10. Построение из экспортированного XML и проверяемых координат в мм."""
import sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb4_project import *
import pcbnew as k
from math import hypot
mm=k.FromMM
def vec(x,y):return k.VECTOR2I(mm(x),mm(y))
def pt(x,y):return vec(30+x,50+y)
F,B,S=k.F_Cu,k.B_Cu,k.F_SilkS
board=k.BOARD()
board.SetCopperLayerCount(2)
settings=board.GetDesignSettings()
settings.SetBoardThickness(mm(1.6))
settings.SetAuxOrigin(pt(0,H))
title=board.GetTitleBlock()
title.SetTitle('PCB4    /    SWITCHING    /    LAB 1  2  5')
title.SetRevision('14')
title.SetCompany('Laboratory stand')
tree=ET.parse(dest/'PCB4.xml')
parts={a.get('ref'):a for a in tree.findall('components/comp')}
schem=(dest/'PCB4.kicad_sch').read_text(encoding='utf8')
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
def put(ref,x,y,rot=0,label=None):
    assert ref not in devices
    lib,model=fp(ref).split(':')
    f=k.FootprintLoad(str(libs/(lib+'.pretty')),model)
    f.SetFPIDAsString(fp(ref))
    if ref=='J9':
        # Сквозная площадка под пайку жилы. Отдельного корпуса на J9 нет.
        f.Models().clear()
        f.SetAttributes(f.GetAttributes() & ~k.FP_EXCLUDE_FROM_BOM)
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
        f.SetPath(k.KIID_PATH('/'+uid+'/'+c.findtext('tstamps').strip()))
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
def wire(*points,w=.4,l=F,net=None,late=False):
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

for a,b in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
    line(a,b,k.Edge_Cuts,.05)

for i,(x,y) in enumerate(posts,1):put('H'+str(i),x,y)
def conn(id,x,y,txt2,rot=0):
    r='J'+str(id)
    n=len(ports[r])
    mid=(n-1)*1.25
    if rot:
        put(r,x,y,rot,(5.65,-mid,90))
        txt(x-6,y-mid,txt2,.94,.15)
    else:
        put(r,x,y,rot,(mid,-5.1))
        txt(x+mid,y+6.25,txt2,1,.17)
    if rot:txt(x,y+4.2,'1',.95,.17)
    else:txt(x-4.2,y,'1',.95,.17)
    # Привязка к лепесткам дублируется со стороны пайки.
    for j,(_,to) in enumerate(ports[r],1):
        u,v=xy(pn(r,j))
        sh=to.split('[')[-1].strip(']') if '[' in to else to[1:] if to.startswith('X') else str(j)
        if rot:txt(u+3.6,v,sh,.8,.135,k.B_SilkS)
        else:txt(u,v+3,sh,.78,.13,k.B_SilkS)
    if rot:txt(x-9.5,y-mid,r+' / S3',1,.15,k.B_SilkS)
    else:txt(x+mid,y-3.8,r+' / '+(panel[r][0] if r in panel else inputs[r+'.1'][0].split('.')[0]),.92,.15,k.B_SilkS)
conn(4,14,14,'CODE')
conn(503,14,42,'S1 NEG')
conn(504,14,71,'S4 MODE')
conn(1,40,14,'E1')
conn(5,54,14,'V1')
conn(501,40,42,'S1   +/-')
conn(502,50,73,'S4   G / S')
conn(510,70,42,'X1 - X3')
conn(7,80,14,'A1')
conn(8,93,14,'A2')
conn(511,93,42,'X10 - X14')
conn(2,110,14,'E2')
put('J9',122,14,0,(0,-5.1))
txt(122,20.25,'IGND',.92,.15)
txt(122,10.2,'J9 / J307',.86,.14,k.B_SilkS)
conn(3,138,10,'RANGE')
conn(506,138,26,'S2   10 / 25 V')
conn(505,99,64,'S2   E2')
conn(508,103,80,'S3   PARK')
conn(512,170,14,'X15 - X20')
conn(6,176,42,'V2')
conn(507,176,80,'S3',90)
put('R6',58,58,0,(5.08,-3.2))
put('R5',122,75,90,(3.5,-5.08,90))
txt(63.08,61.3,'100k',.88,.15)
txt(118,71,'10k',.88,.15)
# Разнесённые области контактов STM32 и аналоговых цепей без общих полигонов.
wire('J4.1','J503.1','J504.1')
wire('J4.2','J503.2')
wire('J4.3',(19,53),'J504.2')
wire('J4.4',(21.5,54),'J504.3')
wire('J1.1',(44,10),(50,10),'J5.1',w=.5)
wire('J1.2',(46.5,18),(52.5,18),'J5.2',w=.5)
wire('J1.1','J501.1','J501.2',w=.5)
wire('J1.2',(42.5,21),'J501.3','J501.4',w=.5)
wire('J501.5','J502.1')
wire('J501.6','J502.2')
wire('J502.4','J502.5')
wire('J502.4','R6.1')
wire('J502.3',(55,53),(63,45),(67,45),'J510.1',l=B)
wire('J510.2',(72.5,24),'J7.2',w=.5)
wire('J502.6','R6.2','J510.3',w=.5,late=True)
wire('J510.3',(75,53),(86,64),'J505.1',w=.5)
wire('J8.1','J511.1',w=.5)
wire('J511.2','J511.3','J511.4',w=.5)
wire('J512.3','J512.4','J512.5',w=.5)
wire('J3.1','J506.1')
wire('J3.2','J506.2','J506.3')
wire('J2.1','J505.5',w=.5,late=True)
wire('J2.2','J505.6',w=.5,late=True)
wire('J2.2','J9.1',w=.5)
wire('J505.6',(114.5,67),(119.84,67),'R5.2',w=.4,l=B)
wire('J508.4','R5.1',l=B,late=True)
wire('J7.1',(80,26),(88,34),(88,46),(101.5,59.5),'J505.2',l=B,w=.5)
wire('J505.2','J508.1','J508.2',w=.5,late=True)
wire('J511.5','J505.3','J505.4',w=.5)
wire('J505.7','J505.8',(151,29.5),(167,29.5),'J512.6',l=F,w=.5)
wire('J6.1',(173.5,44.5),(173.5,62.5),'J507.7',w=.4)
wire('J6.2',(178.5,60),'J507.8',w=.4)
wire('J505.1',(96,67),(96,81),(103,88),(168,88),'J507.1',l=B)
wire('J508.2',(111.5,86),(167.5,86),'J507.2',l=F)
wire('J505.4',(111.5,69),(113,69),(125,81),(170,81),'J507.3','J507.4',l=F,w=.5)
wire('J512.1','J512.2',w=.5)
wire('J8.2',(100.5,19),(165,19),'J512.1',l=B,w=.5)
wire('J512.1',(170,61.5),'J507.6','J507.5',l=B,w=.5)
wire('J507.5',(168,78),(130,78),(125,83),(111,83),'J508.3',l=B,w=.4)

line((30,4),(30,90),S,.32)
line((32,4),(32,90),S,.15)
txt(16,29,'STM32',1.65,.26)
txt(16,57,'DGND',1.14,.18)
txt(17,84,'LOGIC',1.08,.18)
txt(50,29,'BIAS    /    E1',1.41,.23)
txt(86,28,'A1   /   A2',1.32,.21)
txt(116,29,'SUPPLY',1.24,.2)
txt(176,28,'DIODE   /   BJT',1.28,.2)
line((35,33),(126,33))
line((153,33),(193,33))
txt(82,79,'FET',1.4,.22)
txt(82,83,'LAB  2',.98,.15)
txt(148,48,'PCB4',3.6,.6)
txt(148,55,'SWITCHING',1.55,.27)
txt(148,61,'LAB   1    2    5',1.2,.19)
txt(148,67,'REV   14',1.06,.17)
line((130,39),(165,39),S,.24)
line((130,73),(165,73),S,.24)
txt(56,87,'FRONT',1,.16)
txt(151,87,'FRONT',1,.16)
def rev(x,y,s,h=1.1):txt(x,y,s,h,.16,k.B_SilkS)
rev(103,30,'PCB4    /    REV 14    /    LAB STAND',1.5)
rev(52,27,'J1   E1        J5   V1')
rev(16,29,'1 DGND   2 NEG',.96)
rev(16,33,'3 FET   4 LAB5',.96)
rev(62,53,'R6   100k')
rev(145,58,'S2  /  S3  /  S4',1.55)
rev(145,64,'ONE SHAFT',1.12)
rev(145,70,'A    B    C',1.15)
rev(75,87,'FET    /    A4')
rev(154,87,'DIODE    /    A3    A5')
rev(51,64,'S1   -   +')
rev(89,54,'1    2    5',1.42)
rev(123,59,'R5  10k')
assert set(parts)==set(devices)-{f'H{i}' for i in range(1,7)}
assert all(r+'.'+p in pads for r,p in pins)
k.SaveBoard(str(dest/'PCB4.kicad_pcb'),board,True)
print(len(devices),'positions',len(pads),'contacts',len(board.GetTracks()),'tracks')


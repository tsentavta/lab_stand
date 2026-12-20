"""PCB3, KiCad 10. Построение из экспортированного XML и проверяемых координат в мм."""
import sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb3_project import *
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
title.SetTitle('PCB3    /    4 x OLED    /    SPI1')
title.SetRevision('13')
title.SetCompany('Laboratory stand')
tree=ET.parse(dest/'PCB3.xml')
parts={a.get('ref'):a for a in tree.findall('components/comp')}
schem=(dest/'PCB3.kicad_sch').read_text(encoding='utf8')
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
    f=k.FootprintLoad(str((dest if lib=="PCB3" else libs)/(lib+'.pretty')),model)
    f.SetFPIDAsString(fp(ref))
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
    if ref.startswith('C') or ref=='J401':
        # Вид от дисплеев. Разъём и конденсаторы устанавливаются с тыльной стороны.
        f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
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

for a,b in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
    line(a,b,k.Edge_Cuts,.05)
zone('/DGND',k.In1_Cu,(.85,.85,W-.85,H-.85))
zone('/3V3',k.In2_Cu,(.85,.85,W-.85,H-.85))
for i,(x,y) in enumerate(posts,1):put('H'+str(i),x,y)
put('J401',382,14.4,0,(-1.27,-7.7))
def rev(x,y,s,h=.98,pen=.16):txt(x,y,s,h,pen,k.B_SilkS)
def lines(points,net,l=F,w=.25):wire(*points,w=w,l=l,net='/'+net)
for i,((x,y),ch) in enumerate(zip(centers,channels),1):
    ds='DS'+str(i)
    cap='C'+str(i+2)
    put(ds,x,y,0,(0,-14.65))
    put(cap,x+6.35,14.6,0,(4.6,0))
    for pin in [1,2]:
        wire(pn(ds,pin),pn(cap,pin),w=.42,l=B,late=True)
    wire(ds+'.3',(x+2.54,8.95),w=.25)
    wire(ds+'.4',(x,13.05),w=.25)
    for p,py in [(6,15.75),(7,18.75),(5,21.5+(i-1)*2.05)]:
        pin=pn(ds,p)
        px=xy(pin)[0]
        wire(pin,(px,py),w=.25,l=B)
        via(pads[pin][1],px,py)
    # Знак первого контакта остаётся видимым за верхней кромкой модуля.
    txt(x+7.62,6.38,'1',.86,.15)
    line((x+7.25,7.22),(x+7.99,7.22))
    txt(x+22,16.8,ch,2.55,.4)
    txt(x+22,22.2,'CS_'+ch,.94,.16)
    txt(x+22,25.3,['PB6','PC7','PA9','PA8'][i-1],.9,.15)
    if i!=4:
        line((x+30,8),(x+30,32),S,.23)
        txt(x+53,17.25,['E1  /  V','DUT  /  V','DRAIN  /  mA'][i-1],1.5,.24)
        txt(x+53,22.7,'OLED  128 x 64',.92,.15)
        line((x+77,8),(x+77,32),S,.23)
    rev(x,5.3,ds+'    /    '+ch,1.42,.23)
    rev(x,8,'VCC GND DIN CLK CS DC RES',.8,.13)
    rev(x,23.5,ch,2.6,.38)
    rev(x,28,'SSD1315  /  SPI',.91,.15)
    if i<4:
        rev(x+53,16.8,['PCB3   /   REV 13','3V3    /    SPI1','J401    -    J308'][i-1],1.38,.21)
        rev(x+53,22,['OLED   0.96   D','SCK   MOSI   DC   RST','IDC    2 x 5    1:1'][i-1],.94,.16)
# Синхронизация и данные проходят по F.Cu без смены слоя, над сплошным DGND.
lines([(x,13.05) for x,_ in centers]+[(368,13.05),(373.16,18.21),(380.73,18.21),'J401.3'],'SCK')
lines([(x+2.54,8.95) for x,_ in centers]+[(369,8.95),(376.99,16.94),'J401.4'],'MOSI')
lines([(x-5.08,15.75) for x,_ in centers]+[(367,15.75)],'DC')
via('/DC',367,15.75)
lines([(367,15.75),(374,15.75),(376.46,18.21),(380.73,18.21),'J401.5'],'DC',B)
lines([(x-7.62,18.75) for x,_ in centers]+[(371,18.75),(371.73,19.48),'J401.6'],'RST')
for i,((x,y),name) in enumerate(zip(centers,channels)):
    start=21.50+2.05*i
    finish=[20.75,22.02,23.29,24.56][i]
    last=380.73 if i%2==0 else 379.46
    lines([(x-2.54,start),(371,start),(371+start-finish,finish),(last,finish),'J401.'+str(7+i)],'CS_'+name)
txt(381,5.6,'PCB3',1.95,.3)
txt(381,9.1,'REV 13',1,.17)
txt(381,31.1,'J401',1.4,.22)
txt(381,34.8,'SPI1   /   3V3',.94,.16)
rev(380.73,33,'TO  J308',1.18,.19)
rev(390.1,14.4,'1  +3V3',.84,.15)
rev(390.1,24.56,'9 CS_A1',.84,.15)
assert set(parts)==set(devices)-{f'H{i}' for i in range(1,11)}
assert all(r+'.'+p in pads for r,p in pins)
k.SaveBoard(str(dest/'PCB3.kicad_pcb'),board,True)
# Страница A2 вмещает длинную плату в натуральную величину.
p=dest/'PCB3.kicad_pcb'
write(p,read(p).replace('(paper "A4")','(paper "A2")'))
print(len(devices),'positions',len(pads),'contacts',len(board.GetTracks()),'tracks and vias')


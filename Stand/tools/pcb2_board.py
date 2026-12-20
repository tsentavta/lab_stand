"""PCB2, KiCad 10. Построение из экспортированного XML и проверяемых координат в мм."""
import sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb2_project import *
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
settings.SetAuxOrigin(pt(0,106))
title=board.GetTitleBlock()
title.SetTitle('PCB2    /    STM32    /    digital meters')
title.SetRevision('12')
title.SetCompany('Laboratory stand')
tree=ET.parse(dest/'PCB2.xml')
parts={a.get('ref'):a for a in tree.findall('components/comp')}
schem=(dest/'PCB2.kicad_sch').read_text(encoding='utf8')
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
    f=k.FootprintLoad(str((dest if lib=="PCB2" else libs)/(lib+'.pretty')),model)
    f.SetFPIDAsString(fp(ref))
    if ref=='J307':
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


# Внутренние слои. Медные области разных групп не перекрываются даже в проекции.
D=[(1,1),(217,1),(217,105),(131.5,105),(131.5,27.5),(1,27.5)]
for layer,name in [(k.In1_Cu,'/DGND'),(k.In2_Cu,'/3V3')]:zone(name,layer,D)
for (a,c,g,p) in [(1,36.5,'V1N','5V_V1'),(39.5,74.5,'V2N','5V_V2'),(77.5,128.5,'IGND','5V_I')]:
    for layer,n in [(k.In1_Cu,g),(k.In2_Cu,p)]:zone('/'+n,layer,(a,30.66,c,105))
for x,y,w,h in [(0,0,218,0),(218,0,218,106),(218,106,0,106),(0,106,0,0)]:line((x,y),(w,h),k.Edge_Cuts,.05)
for j,(x,y) in enumerate([(5,5),(132,5),(213,5),(5,101),(130,101),(213,101)],1):put('H'+str(j),x,y)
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
def tap(pin,x,y,w=.35,late=False):
    wire(pin,(x,y),w=w,late=late)
    via(pads[pin][1],x,y)
def mount(r,x,y,rot=0,off=(0,-2.1)):
    put(r,x,y,rot,off)
    return tuple(pn(r,v) for v in range(1,3))
def cap(i,*a):return mount('C'+str(i),*a)
def res(i,*a):return mount('R'+str(i),*a)
def pair(r,x,y,dx,dy,w=.32):
    for pin in [1,2]:
        a=pn(r,pin)
        X,Y=xy(a)
        tap(a,X+dx,Y+dy,w)
def rev(x,y,t,h=1.05):txt(x,y,t,h,.17,k.B_SilkS)
put('M1',136,3,0,(35,12))
# Ввод и общий участок питания. Независимые ветви предохранителей.
put('J301',118.8,9.5,0,(-5.3,-2,90))
a,b=cap(1,121.475,16.4,0,(0,3.5))
tap(b,125.2,16.4,.55)
wire('J301.1',a,w=1.0)
wire('J301.1',(118.8,4),(110.5,4),(72.5,4),(34.5,4),w=1.1,l=B)
wire(a,(124.5,20.9),(132,20.9),(145,33.9),(145,38.1),'M1.7.6',w=.8,late=True)
txt(122.5,2.9,'1 +5V  2 GND',.9,.15)
for j,(x,t) in enumerate([(12,27),(50,65),(88,113)],1):
    ps='PS'+str(300+j)
    fuse='F'+str(300+j)
    iso='U'+str(6+j)
    c=18+(j-1)*4
    sda,scl=['/VD1','/VD2','/IDATA'][j-1],['/VC1','/VC2','/ICLK'][j-1]
    put(fuse,x+22.5,11,180,(-11.25,-6.5))
    wire(fuse+'.1',(x+22.5,4),w=.85,l=B)
    put(ps,x,24,-90,(0,16.95))
    put(iso,t,29.08,90,(5.22,0,90))
    # Ёмкости входа и выхода DC/DC. Контакт 6 — местный возврат.
    a,b=cap(c,x-7,25.065,90,(-2.45,0,90))
    wire(fuse+'.2',(x,15.7),(x-4.9,20.6),(x-4.9,25.3),(x-3.66,26.54),ps+'.2',w=.7)
    wire(a,(x-3.66,26.54),w=.55)
    tap(b,x-8.95,23.59)
    a,b=cap(c+1,x-7,33.095,-90,(-2.45,0,90))
    wire(ps+'.4',a,w=.55)
    tap(b,x-7,36.5)
    # Керамика с обеих сторон барьера ISO1640.
    a,b=cap(c+2,t-5.4,24.45,180,(0,-2.25))
    wire(iso+'.8',(t-1.905,24.45),a,w=.36)
    tap(a,t-4.45,22.55)
    tap(b,t-8.05,24.45)
    tap(iso+'.5',t+1.905,24.45)
    a,b=cap(c+3,t-5.4,33.8,180,(0,2.1))
    wire(iso+'.1',(t-1.905,33.8),a,w=.36)
    tap(a,t-4.45,31.9)
    tap(b,t-8.05,33.8)
    tap(iso+'.4',t+1.905,33.8)
    for pin,px,y in [(7,t-.635,21.6),(6,t+.635,19.6)]:tap(pn(iso,pin),px,y,.24)
    ra,rb=res(331+2*(j-1),t-4.8,38.5,0,(0,2))
    rc,rd=res(332+2*(j-1),t+4.8,38.5,180,(0,2))
    tap(ra,t-7.4,38.5)
    tap(rc,t+7.4,38.5)
    wire(iso+'.2',(t-.635,38.5),rb)
    wire(iso+'.3',(t+.635,38.5),rd)
    for left,right in [(x-10,x-5.95),(x+4.15,t-3.75)]:
        if right>left:line((left,29.08),(right,29.08),S,.2)
    txt(x+11.25,18.25,'T500m',.84,.14)
for x in [38,76,130]:
    for y in range(32,96,5):line((x,y),(x,y+2),S,.18)
for x,t in [(19,'V1'),(57,'V2'),(103,'A1   /   A2')]:
    rev(x,55,t,2.4)
    rev(x,60,'ISOLATED   5V',1.12)
# Два симметричных входа. Повторители рядом с делителями, RC-фильтр у выводов 4 и 5.
for j in [1,2]:
    off=(j-1)*38
    def q(x,y):return (off+x,y)
    def u(pin):return 'U'+str(2*j-1)+'.'+str(pin)
    def v(pin):return 'U'+str(2*j)+'.'+str(pin)
    def rv(n):return 311+(j-1)*8+n
    c=7+(j-1)*3
    mount('U'+str(2*j),*q(21,50),0,(0,-3.45))
    mount('U'+str(2*j-1),*q(18.4,65.5),0,(0,4.32))
    a,b=cap(c,*q(24.65,63.595),0,(0,-2.0))
    wire(u(8),a,w=.4)
    for pin in (a,b):
        x,y=xy(pin)
        tap(pin,x,y+1.77)
    a,b=cap(c+2,*q(27.2,50.95),-90,(3,0))
    wire(v(8),a,w=.29)
    for pin in [a,b]:
        x,y=xy(pin)
        tap(pin,x+1.65,y)
    tap(v(1),*q(17.2,48.35),w=.2,late=True)
    tap(v(3),*q(16.2,50),w=.2)
    wire(v(6),q(24.7,51),w=.2)
    wire(v(7),q(24.7,50.5),q(24.7,51),w=.2)
    via(pads[v(6)][1],*q(24.7,51))
    wire(v(9),q(25.15,49.5),q(26.365,48.285),q(26.365,38.5),w=.21)
    wire(v(10),q(24.1,49),q(24.9,48.2),q(24.9,46.5),w=.21)
    for x,y in [(24.9,46.5),(27.635,41.5)]:via('/VC'+str(j),*q(x,y))
    wire(q(27.635,41.5),q(24.9,46.5),w=.22,l=B,net='/VC'+str(j))
    wire(q(27.635,41.5),q(27.635,38.5),net='/VC'+str(j))
    a,b=cap(c+1,*q(16.4,53.95),0,(-3.95,0))
    wire(v(4),q(16.8,50.5),q(15.45,51.85),a,w=.21)
    wire(v(5),q(18.35,51),q(17.35,52),b,w=.21)
    rp,rpa=res(rv(6),*q(15.45,58.6),90,(-3.25,0))
    rn,rna=res(rv(7),*q(18.95,58.6),90,(3.2,0))
    wire(a,rpa)
    wire(b,q(17.35,55.2),rna)
    wire(rp,u(1),u(2),late=True)
    wire(rn,q(18.95,62),q(18.4,62.55),q(18.4,64.1),q(19.165,64.865),u(7),u(6))
    tap(u(4),*q(14.35,67.405))
    for side in (0,1):
        x=10 if side==0 else 26
        sy=1 if side==0 else -1
        divider=[]
        for n in range(3):
            y=81-5*n
            a,b=res(rv(3*side+n),*q(x,y),180*side,(-4.95*sy,0))
            divider.append(b)
            if side or n>0:tap(a,*q(x-3.05*sy,y))
        wire(*divider)
        wire(divider[2],q(x+sy*1.4625,68.65),u(3 if side==0 else 5),late=False)
    jack='J'+str(302+j)
    put(jack,*q(16,98.5),0,(2.54,-6.8))
    wire(jack+'.1',q(16,92),q(8.5375,84.5375),'R'+str(rv(0))+'.1',w=.38)
    txt(*q(7.6,90),'V'+str(j),1.9,.28)
    txt(*q(14.45,91.7),'+',1.3,.2)
    txt(*q(22.6,91.7),'-',1.3,.2)
    txt(*q(9,46),'0x4'+str(7+j),.94,.15)
    txt(*q(8,49),'ADS1115',.85,.14)


# Прямые и измерительные цепи тока расходятся у самих площадок шунтов.
for j,x in [(1,89),(2,115)]:
    ina='U'+str(j+4)
    sh='RS'+str(j)
    jack='J'+str(j+304)
    c=13+2*(j-1)
    def pin(n):return pn(ina,n)
    mount(ina,x,68,-90,(4.6,0))
    a,b=cap(c+1,x-4.9,70.15,180,(-.5,2.15))
    wire(pin(6),a,w=.28)
    for p in [a,b]:
        xx,y=xy(p)
        tap(p,xx,y-1.65)
    wire(pin(7),(x-.5,71.5),(x,71.5),pin(8),w=.21)
    via('/IGND',x-.5,71.5)
    a,b=cap(c,x+1.35,74,180,(4.05,0))
    wire(pin(9),(x+.5,72.9),b,w=.2,late=True)
    wire(pin(10),(x+1,71.4),(x+2.3,72.7),a,w=.2)
    pp,pp2=res(327+2*(j-1),x+4.3125,78.6,90,(3.35,0))
    nn,nn2=res(328+2*(j-1),x-1.6125,78.6,90,(-3.35,0))
    wire(pp2,a,late=True)
    wire(nn2,b,late=True)
    mount(sh,x+1.35,84.8,180,(0,3.25))
    wire(pp,sh+'.1',w=.26)
    wire(nn,sh+'.2',w=.26)
    put(jack,x+2.6,98,180,(-1.25,-5.7))
    for number in ['1','2']:wire(jack+'.'+number,sh+'.'+number,w=.8,late=True)
    tap(pin(1),x+2.55,64.05,.2)
    tap(pin(2),x+.5,63.5,.2)
    wire(pin(4),(x-.5,62),(x+1.25,60.25),(x+1.25,51),w=.22)
    tap(pin(5),x-1,55,.21)
    txt(x+1.35,45,'A'+str(j),1.65,.25)
    txt(x+1.35,48,'INA228     0x4'+str(j-1),.87,.15)
    txt(x-3.1,92.3,'-',1.25,.2)
    txt(x+5.8,92.3,'+',1.25,.2)
    txt(x+1.35,103.6,'A'+str(j),1.25,.2)
wire((112.365,38.5),(112.365,51),net='/IDATA')
wire((90.25,51),(112.365,51),(116.25,51),net='/IDATA')
wire((113.635,38.5),(113.635,42.5),net='/ICLK')
via('/ICLK',113.635,42.5)
wire((113.635,42.5),(113.635,55),net='/ICLK',l=B)
wire((88,55),(113.635,55),(114,55),net='/ICLK',l=B)
a,b=cap(17,97,39,-90,(3.4,0))
tap(a,98.7,38.05)
tap(b,98.7,39.95)
put('J307',103.35,98,0,(0,-3.1))
txt(103.35,101.5,'E2_N',.9,.16)
txt(103.35,86,'0R5',1.15,.2)
txt(103.35,89,'KELVIN',.91,.16)
# Модуль и шлейфы. Все сигналы доступны с нижних штырей ST morpho.
put('J302',149.5,97,180,(-3.75,-5.25))
put('J308',211.5,51.9,0,(1.27,-7.6))
for n,y in enumerate([67.72,70.26,72.8]):
    a,b=res(303+n,148,y,180,(4.9,0))
    tap(a,151.35,y)
    wire(b,'M1.7.'+str(28+2*n))
    px=147-2.5*n
    wire('M1.7.'+str(28+2*n),(px+3,y),(px+3,83),(px,86),'J302.'+str(2+n),l=B,w=.24)
a,b=cap(2,146.7,52.48,0,(0,2.35))
wire('M1.7.16',a,w=.48)
tap(b,148.175,50.5)
tap(a,145.225,50.5)
for j,(y,s,mp) in enumerate([(21.6,'SDA',5),(19.6,'SCL',3)]):
    xx=115+14*j
    a,b=res(301+j,xx,y-3.4,-90,(-3.1 if j==0 else 3.1,0))
    tap(a,xx,y-5.95)
    tap(b,xx,y,.24)
    xs=[26.365+1.27*j,64.365+1.27*j,112.365+1.27*j,xx]
    wire(*[(x,y) for x in xs],(175+5*j,y),'M1.10.'+str(mp),net='/'+s,l=B,w=.25)
for r,number in [(306,33),(307,17),(308,19),(309,21),(310,23)]:
    tag='M1.10.'+str(number)
    y=xy(tag)[1]
    a,b=res(r,194.6,y,0,(-5.05,0))
    tap(a,191.9,y)
    wire(tag,b)
# Выходы SPI и выбора CS. В каждой паре линии разведены по разным внешним слоям.
for num,idx,sgn in [(11,3,1),(15,4,1),(17,7,1),(19,8,1),(21,9,1),(23,10,1),(29,5,-1),(33,6,-1)]:
    p='M1.10.'+str(num)
    q='J308.'+str(idx)
    y=xy(p)[1]+sgn*1.27
    l=F if idx%2 else B
    if idx==5:
        waypoint=[(211.75,68.99),(216,64.74),(216,58.9),(215.35,58.25),(212.77,58.25)]
    elif idx==6:
        waypoint=[(207,74.07),(216,65.07),(216,58.94)]
    elif idx in (4,8,10):
        via_y=xy(q)[1]-1.27
        waypoint=[(207.8,via_y),(212.77,via_y)]
    else:waypoint=[(208.6,xy(q)[1])]
    wire(p,(201.48,y),(204.15,y),*waypoint,q,w=.21,l=l)
txt(171,19,'NUCLEO-F401RE',1.9,.31)
txt(171,24.6,'ST-LINK   /   USB',1.1,.18)
txt(141,31.4,'CN7',1.05,.17)
txt(201.3,31.4,'CN10',1.05,.17)
txt(171,41,'PCB2',3,.43)
txt(171,47,'STM32    /    METERS',1.3,.21)
txt(171,59,'JP5   2-3      E5V',1.05,.17)
txt(171,62.5,'JP1    OPEN',1.05,.17)
txt(212.3,70,'OLED',1,.16)
txt(212.3,73,'SPI1',1,.16)
txt(145.75,103,'MODE',1,.17)
txt(178,94.6,'PCB2    /    STM32',2.3,.34)
txt(178,100.1,'V1    V2    A1    A2      /      REV 12',1,.17)
rev(171,21,'PCB2    /    12',2.2)
rev(171,28,'NUCLEO-F401RE   /   MB1136',1.1)
rev(171,37,'CN10                     CN7',1.1)
rev(171,50,'J301    1  +5V    2  GND')
rev(171,54,'J302    GND  NEG  FET  LAB5')
rev(171,58,'J308    OLED   1 - 10')
rev(171,70,'JP5    E5V     /     USB LAST')
rev(171,76,'ST MORPHO    2 x 19')
for x,j in [(18.54,303),(56.54,304),(90.35,305),(116.35,306)]:
    rev(x,90,'J'+str(j)+'    1 +    2 -',1)
rev(103.35,94,'IGND',1)
assert set(parts)==set(devices)-{f'H{i}' for i in range(1,7)},set(parts)-set(devices)
assert all(r+'.'+p in pads for r,p in pins)
k.SaveBoard(str(dest/'PCB2.kicad_pcb'),board,True)
print(len(devices),'positions',len(pads),'contacts',len(board.GetTracks()),'tracks and vias')


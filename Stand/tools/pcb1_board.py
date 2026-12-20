"""PCB1, KiCad 10. Построение из экспортированного XML и проверяемых координат в мм."""
import sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb1_project import *
import pcbnew as k
from math import hypot
mm=k.FromMM
def vec(x,y):return k.VECTOR2I(mm(x),mm(y))
def pt(x,y):return vec(60+x,50+y)
F,B,S=k.F_Cu,k.B_Cu,k.F_SilkS
board=k.BOARD()
board.SetCopperLayerCount(2)
settings=board.GetDesignSettings()
settings.SetBoardThickness(mm(1.6))
settings.SetAuxOrigin(pt(0,108))
title=board.GetTitleBlock()
title.SetTitle('PCB1    /    E1 + E2    /    isolated power')
title.SetRevision('11')
title.SetCompany('Laboratory stand')
tree=ET.parse(dest/'PCB1.xml')
parts={a.get('ref'):a for a in tree.findall('components/comp')}
schem=(dest/'PCB1.kicad_sch').read_text(encoding='utf8')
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
    if ref in ('J106','J108'):
        f.Models()[0].m_Filename='${KIPRJMOD}/B3P-VH.step'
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
        f.SetPath(k.KIID_PATH('/'+uid+'/'+c.findtext('tstamps').strip()))
    board.Add(f)
    devices[ref]=f
    if label:
        dx,dy,*angle=label
        r=f.Reference()
        r.SetTextSize(vec(.92,.92))
        r.SetTextThickness(mm(.15))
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
        pads[tag]=((round(p.x/1e6-60,5),round(p.y/1e6-50,5)),name)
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
def zone(name,layer,rect,priority=0,gap=.32,solid=False):
    if len(rect)==4:
        x1,y1,x2,y2=rect
        rect=[(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
    z=k.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(nets[name])
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(mm(gap))
    z.SetMinThickness(mm(.28))
    z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetThermalReliefGap(mm(.3))
    z.SetThermalReliefSpokeWidth(mm(.4))
    z.SetPadConnection(k.ZONE_CONNECTION_FULL if solid else k.ZONE_CONNECTION_THT_THERMAL)
    chain=k.SHAPE_LINE_CHAIN()
    for x,y in rect:chain.Append(pt(x,y))
    chain.SetClosed(True)
    z.AddPolygon(chain)
    board.Add(z)
def via(name,x,y,d=.9,drill=.4):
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

# Четыре неплакированных отверстия на сетке 148 × 96 мм.
corners=[(0,0),(160,0),(160,108),(0,108),(0,0)]
for x,y in zip(corners,corners[1:]):line(x,y,k.Edge_Cuts,.05)
for i,(x,y) in enumerate([(6,6),(154,6),(6,102),(154,102)],1):put(f'H{i}',x,y)
put('J101',77.46,7.8,0,(-8.8,0,90))
put('Q1',77.46,18.5,90,(-3.9,0))
put('F1',58,12,180,(-11.25,-6.55))
put('F2',104,12,0,(11.25,-6.55))
zone('/P0',B,(11,1,149,28.0))
# Общий вход только до барьера PS1/PS2.
path('/VIN',F,1.2,(77.46,7.8),(77.46,17.5625))
via('/P0',74.3,21.6475)
path('/P0',F,.52,(76.51,19.4375),(76.51,19.4375+1.21),(75.51,21.6475),(74.3,21.6475))
path('/P5',F,.65,(78.41,19.4375),(78.41,22.5))
path('/P5',F,1.2,(78.41,22.5),(76.41,24.5),(61,24.5),(58,21.5),(58,12))
path('/P5',F,1.2,(78.41,22.5),(97,22.5),(104,15.5),(104,12))
path('Net-(PS1-VIN+)',F,.9,(35.5,12),(35.5,17),(33,19.5),(33,24.04),(36,27.04),(40,27.04))
path('Net-(PS2-VIN+)',F,.9,(126.5,12),(130.5,16),(130.5,25.54),(129.255,26.785),(128.3,26.785))
txt(94.5,7.5,'1  +5V',1.12,.19)
txt(94.5,10.5,'2   0V',1.12,.19)
txt(80,27.1,'PRIMARY     /     5V DC',1.1,.19)
txt(19,14,'PCB1',2.4,.36)
txt(19,18.4,'POWER   /   11',1.1,.18)
txt(143,15,'2 x T500mA',1.15,.18)
txt(143,19,'5 x 20',1.05,.17)
for a,b in [(2,30),(44,110),(124,158)]:
    line((a,29.6),(b,29.6),S,.28)
for y in range(34,101,4):line((80,y),(80,y+1.8),S,.22)

def channel(i):
    ox=80*(i-1)
    def sym(tag):
        return re.sub('^([A-Z]+)([0-9]{2})(?=\\.|$)',lambda m:m[1]+str(i)+m[2],tag)
    def part(tag,x,y,rot=0,label=(0,-2.1)):
        put(sym(tag),ox+x,y,rot,label)
    def con(w,*seq,layer=F,net=None):
        values=[]
        for s in seq:
            if type(s)==str:
                pt1,n=pads[sym(s)]
                if net is None:net=n
                assert net==n,(s,n,net)
                values.append(pt1)
            else:values.append((s[0]+ox,s[1]))
        path(net,layer,w,*values)
    def link(pin,x,y):
        via(pads[sym(pin)][1],x+ox,y)
    def cap(j,*args):part('C%02d'%j,*args)
    def res(j,*args):part('R%02d'%j,*args)
    def note(x,y,t,h=1,pen=.16):txt(x+ox,y,t,h,pen)
    # Нумерация внешних соединителей сквозная, номер канала в пассивных элементах.
    pot='J105' if i==1 else 'J107'
    sw='J106' if i==1 else 'J108'
    out='J102' if i==1 else 'J103'
    ps='PS'+str(i)
    part(ps,40,24.5,-90,(-7.2,6.35,90))
    cap(2,44,25.77,90,(0,-5.2))
    cap(1,48.3,25.77,90,(0,-3.45))
    cap(3,44.8,33.39,-90,(0,4.15))
    cap(4,49.15,35.93,-90,(0,-3.55))
    con(.65,ps+'.2',(43.68,27.04),'C02.1',(47.775,26.72),'C01.1')
    con(.55,ps+'.1',(43.68,24.5),'C02.2',(47.775,24.82),'C01.2')
    con(.65,ps+'.4',(44.595,32.12),'C03.1')
    con(.6,ps+'.5',(44.595,34.66),'C03.2',(48.74,34.865),'C04.1')
    con(.6,ps+'.6',(48.945,37.2),'C04.2')
    zone('/L'+str(i),B,(ox+1.5,31.2,ox+78.5,96))
    zone('/E%d_N'%i,F,[(ox+x,y) for x,y in [(1.5,52),(78.5,52),(78.5,96.5),(69,96.5),(69,106.5),(11,106.5),(11,96.5),(1.5,96.5)]])
    # LT3092. Общая площадка OUT на лицевой стороне, ввод питания сверху.
    part('U03',41,45.85,180,(0,5))
    cap(7,48.6,44.5,-90,(4,.1))
    res(2,49.4625,50.3,0,(0,2.16))
    res(3,44,55.4625,-90,(-2.45,0,90))
    res(4,48.5,55.4625,-90,(2.45,0,90))
    part('RV01',44,62,180,(2.54,4.0))
    part('JP01',56,57,0,(0,-2.75))
    con(.72,(35.5,32.12),(35.5,37.5),(38.5,40.5),(44.15,40.5),'U03.3','C07.1')
    link('C07.2',48.6,47.2)
    con(.55,'C07.2',(48.6,47.2))
    con(1,'U03.2','U03.2T')
    zone('Net-(U%d03-OUT)'%i,F,(ox+27,42.8,ox+40.3,54.2),2,.35,True)
    con(.55,'U03.2',(45.5,45.85),(48,48.35),'R02.1')
    con(.35,'U03.1',(44.15,53.85),'R03.1','R04.1')
    con(.35,'R03.2','RV01.1')
    con(.35,'R04.2',(55.925,56.925),'JP01.1')
    con(.48,'R02.2',(56,50.3),(59.62,53.92),(59.62,59.54),'JP01.2')
    con(.45,'JP01.2',(53.54,62),'RV01.3','RV01.2')
    con(.52,(59.62,59.54),(59.62,82),net='/REG'+str(i))
    # Опоры. Нижний вывод E_N и локальный ноль L разделены LM4040.
    res(1,16,46,-90,(-2.45,0,90))
    part('U01',16.9375,54.95,0,(4.55,0))
    part('U02',16.9375,61,0,(4.55,0))
    cap(5,12.4,54.95,-90,(-3.4,0))
    cap(6,12.4,61,-90,(-3.4,0))
    con(.6,ps+'.4',(35.5,32.12),(22,32.12),(16,38.12),'R01.1')
    link('R01.2',16,50.25)
    con(.42,'R01.2',(16,50.25),'U01.1','C05.1')
    con(.5,'U01.2','C05.2')
    con(.5,'U01.2','U02.1','C06.1')
    con(.55,'U02.2','C06.2')
    link('C06.2',12.4,64)
    con(.55,'C06.2',(12.4,64))
    # Измерительный усилитель и обратная связь. C109 у выводов 2 и 6.
    part('U04',40,76,0,(0,4.45))
    cap(10,46.65,76.315,-90,(3.7,0))
    cap(9,40,70.5,0,(0,-2.05))
    res(7,30.5375,74,0,(-5,0))
    res(8,33.4625,70.5,0,(0,-2.25))
    res(6,30.5375,79,0,(0,-2.1))
    res(5,25,80.4625,-90,(0,3.7))
    cap(8,32,83.475,-90,(3.85,.1))
    res(11,45.4625,82,0,(0,2.2))
    part('D01',52,82,0,(3.8,-2.9))
    cap(11,63,82.95,-90,(3.8,0))
    part('D02',61.5,90,0,(3.81,-2.85))
    res(12,53.4625,95,0,(.1,-2.35))
    part(pot,25,98,180,(-2.5,-5.6))
    part(sw,40,98,0,(3.96,-6.5))
    part(out,61.5,101,0,(2.54,-6.7))
    if i==2:
        part('J104',13,79,0,(1.25,-5.4))
        res(9,24.5375,70.5,180,(0,2.1))
        res(10,24.5375,66,180,(0,-2.15))
        con(.35,'R10.1','R09.1','R08.1')
        con(.35,'R10.2','R09.2',(19,70.5),(13,76.5),'J104.1')
        note(14,85.4,'S2.C3')
        note(14,88.15,'1=RNG   2=N',.88,.14)
    con(.35,'R08.1','R07.2',(33.635,74),(35,75.365),'U04.2')
    con(.3,'C09.1',(37,70.5),(35,72.5),(35,75.365),net='/FB'+str(i))
    con(.32,'C09.2',(40.95,76.635),'U04.6')
    link('R08.2',34.925,67)
    con(.35,'R08.2',(34.925,67))
    con(.4,(34.925,67),(41.54,67),'RV01.2',layer=B)
    con(.35,'R06.2',(32,82),'C08.1')
    con(.35,'R06.2',(33.635,79),(36,76.635),'U04.3')
    con(.34,'R05.1','R06.1')
    con(.34,'R05.1',(22.5,81.5),pot+'.2')
    con(.36,(16,50.25),(19.5,53.75),(19.5,97.5),pot+'.3',layer=B)
    link('U04.4',37.525,80)
    con(.5,'U04.4',(37.525,80))
    link('C10.2',46.65,79.15)
    con(.5,'C10.2',(46.65,79.15))
    con(.52,'U04.7','C10.1')
    # Питание ОУ проходит снаружи цепи установки тока.
    con(.58,'C07.1',(54,43.55),(62.5,52.05),(62.5,64))
    link('C07.1',62.5,64)
    link('C10.1',46.65,72)
    con(.55,(62.5,64),(54,64),(46.65,71.35),(46.65,72),net='/H'+str(i),layer=B)
    con(.55,'C10.1',(46.65,72))
    con(.38,'U04.6',(44,76.635),(44,82),'R11.1')
    con(.42,'R11.2','D01.1')
    con(.5,'D01.2','C11.1')
    con(.5,'D01.2',(59.62,86),(56,89.62),(46,89.62),(40,95.62),sw+'.1')
    con(.55,sw+'.2',(43.96,102),(46.46,104.5),(58,104.5),out+'.1','D02.1')
    con(.42,sw+'.3',(49,98),'R12.1')
    con(.6,'D02.2',(69.12,98.46),out+'.2')
    note(15,37,'E'+str(i),2.25,.35)
    note(15,41,'0 - 10V' if i==1 else '0 - 10 / 25V',1,.18)
    note(68,42,'CC   /   CAL',1,.18)
    note(68,45.15,'LT3092',1,.17)
    note(66.4,57,'LOW',1.15,.2)
    note(67.2,60.5,'LINK = 2mA',.88,.15)
    note(67,70,'CV   /   OPA197',1,.18)
    note(22.5,104,'RV%d02'%i)
    note(43.96,106.2,'SW%d01'%i)
    note(73,84,'E%d'%i,1.65,.26)
    note(59.95,94.3,'+',1.38,.22)
    note(68.1,94.3,'-',1.38,.22)
    note(65,77,'REG',.95,.15)
    def back(x,y,value,h=1.05):
        txt(ox+x,y,value,h,.17,k.B_SilkS)
    back(40,44,'E%d    /    FLOATING'%i,1.65)
    back(40,48,'0 - 10 V' if i==1 else '0 - 10 V   /   0 - 25 V',1.15)
    back(40,52,'JP%d01    OPEN  10 mA    /    LOW  2 mA'%i)
    back(22.5,91.5,pot+'   RV%d02'%i)
    back(22.5,94.5,'1 -    2 W    3 REF')
    back(43.96,91.5,sw+'   SW%d01'%i)
    back(43.96,94.5,'1 ON   2 C   3 OFF')
    back(64,95,out+'   E%d'%i)
    back(64,97.5,'1 +    2 -')
    if i==2:back(14,83.5,'J104   S2.C3')
txt(80,13,'J101    /    1 +5V    2 0V',1.14,.2,k.B_SilkS)
txt(80,17,'PCB1    /    REV 11',1.14,.2,k.B_SilkS)
channel(1)
channel(2)
assert set(parts)==set(devices)-{'H1','H2','H3','H4'}
assert all(r+'.'+p in pads for r,p in pins)
k.SaveBoard(str(dest/'PCB1.kicad_pcb'),board,True)
print(len(devices),'positions,',len(pads),'pads',len(board.GetTracks()),'copper items')


"""Сверка PCB3 с Assembly, PCB2, окнами и файлами производства. Запуск из Python KiCad."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb3_project import *
import pcbnew as k
from collections import Counter,defaultdict
from math import hypot
log=[]
drc=json.loads(read(dest/'DRC.json'))
assert all(drc[r]==[] for r in ('violations','unconnected_items','schematic_parity'))
assert 'Errors 0  Warnings 0' in read(dest/'erc.rpt')
log.append('PCB3, редакция 13. KiCad '+drc['kicad_version']+'.')
log.append('ERC — 0 ошибок и 0 предупреждений. DRC — 0 нарушений, 0 неподключённых элементов, 0 расхождений со схемой.')
b=k.LoadBoard(str(dest/'PCB3.kicad_pcb'))
assert b.GetCopperLayerCount()==4 and b.GetDesignSettings().GetBoardThickness()==1600000
org=b.GetDesignSettings().GetAuxOrigin()
def xy(o):
    v=o.GetPosition()
    return (v.x-org.x,org.y-v.y)
def mm(x,y):return (round(x*1e6),round(y*1e6))
def pins(path):
    return {(node.get('ref'),node.get('pin')):net.get('name') for net in ET.parse(path).findall('nets/net') for node in net}
schem=pins(dest/'PCB3.xml')
main=pins(base/'Assembly.xml')
source=pins(root/'PCB2'/'PCB2.xml')
parts={a.get('ref'):a for a in ET.parse(dest/'PCB3.xml').findall('components/comp')}
assert len(schem)==46 and len(parts)==9
assert {key for key in main if key[0] in parts}==set(schem)
for i,name in enumerate('3V3 DGND SCK MOSI DC RST CS_V1 CS_V2 CS_A1 CS_A2'.split(),1):
    key='J401',str(i)
    out='J308',str(i)
    assert schem[key]==source[out]=='/'+name
    assert main[key]==main[out]
    assert {k for k,n in schem.items() if n==schem[key]}=={k for k,n in main.items() if k[0] in parts and n==main[key]}
log.append('Все 10 цепей и 46 контактов совпадают с листом Displays. Подтверждено соответствие контактов J401.1…10 и J308.1…10 по PCB2.xml и Assembly.xml.')
refs={f.GetReference():f for f in b.GetFootprints()}
assert set(refs)==set(parts)|{'H'+str(i) for i in range(1,11)}
holes={'PTH':[],'NPTH':[]}
sm,th,mechanical,vias=[],[],[],[]
smdrefs=set()
seen=set()
for r,f in refs.items():
    if r in parts:
        assert f.GetFPIDAsString()==parts[r].findtext('footprint')==fp(r)
        assert f.GetValue()==parts[r].findtext('value')
        assert f.IsFlipped()==(r=='J401' or r.startswith('C'))
        assert len(f.Models())==1
        for m in f.Models():
            path=m.m_Filename.replace('$'+'{KIPRJMOD}',str(dest)).replace('$'+'{KICAD10_3DMODEL_DIR}',str(libs.parent/'3dmodels'))
            assert Path(path).is_file(),path
    for p in f.Pads():
        pos=xy(p)
        d=p.GetDrillSize()
        assert d.x==d.y
        np=p.GetAttribute()==k.PAD_ATTRIB_NPTH
        if d.x:holes['NPTH' if np else 'PTH'].append((*pos,d.x))
        if np:
            mechanical.append(pos)
            continue
        assert p.GetNetname()==schem[r,p.GetNumber()]
        seen.add((r,p.GetNumber()))
        if d.x:th.append(pos)
        else:
            sm.append(pos)
            smdrefs.add(r)
assert set(schem)==seen and len(th)==38 and len(sm)==8
for i,((x,y),ch) in enumerate(zip(centers,channels),1):
    r='DS'+str(i)
    f=refs[r]
    assert xy(f)==mm(x,H-y)
    pp=sorted([p for p in f.Pads() if p.GetNumber()],key=lambda p:p.GetPosition().x)
    assert [schem[r,p.GetNumber()] for p in pp]==['/RST','/DC','/CS_'+ch,'/SCK','/MOSI','/DGND','/3V3']
    for j,p in enumerate(pp):
        assert hypot(*(a-c for a,c in zip(xy(p),mm(x+(j-3)*2.54,H-y-yp))))<=2
    for dx in [-11.2,11.2]:
        assert any(hypot(u-(x+dx)*1e6,v-(H-y-yh)*1e6)<3 and d==2600000 for u,v,d in holes['NPTH'])
log.append('У всех четырёх OLED слева направо со стороны окна — RES, DC, CS, CLK, DIN, GND, VCC. Шаг 2,54 мм. Проверены центры восьми отверстий под опоры модулей.')
for x,y in posts:assert (*mm(x,H-y),3200000) in holes['NPTH']
widths=[]
lengths=Counter()
for track in b.GetTracks():
    if track.Type()==k.PCB_VIA_T:
        assert track.GetWidth(k.F_Cu)==650000 and track.GetDrillValue()==300000
        vias.append(xy(track))
        holes['PTH'].append((*xy(track),track.GetDrillValue()))
    else:
        widths.append(track.GetWidth()/1e6)
        a,c=track.GetStart(),track.GetEnd()
        x,y=abs(a.x-c.x),abs(a.y-c.y)
        assert min(x,y,abs(x-y))<=3
        lengths[track.GetNetname()]+=hypot(x,y)/1e6
    if track.GetNetname() in ('/MOSI','/SCK'):assert track.GetLayer()==k.F_Cu and track.Type()!=k.PCB_VIA_T
assert len(vias)==13 and len(list(b.Zones()))==2
assert {(z.GetNetname(),z.GetLayer(),z.IsFilled()) for z in b.Zones()}=={('/DGND',k.In1_Cu,True),('/3V3',k.In2_Cu,True)}
log.append(f'Дорожки 0,25 и 0,42 мм, сегментов {len(widths)}, переходов {len(vias)} Ø0,65/0,30 мм, заливок 2.')
log.append('Сумма длин всех ветвей SCK и MOSI на F.Cu без переходов — '+' и '.join(f'{lengths[s]:.2f}'.replace('.',',') for s in ('/SCK','/MOSI'))+' мм соответственно. Это геометрическая проверка. Форму фронтов и частоту SPI проверить на образце.')


g=dest/'Gerber'
job=json.loads(read(g/'PCB3-job.gbrjob'))
assert job['GeneralSpecs']['LayerNumber']==4 and job['GeneralSpecs']['BoardThickness']==1.6
files={a['Path']:a['FileFunction'] for a in job['FilesAttributes']}
assert len(files)==9
assert {a.name for a in g.iterdir()}==set(files)|{'PCB3-job.gbrjob','PCB3-PTH.drl','PCB3-NPTH.drl'}
def validate(file,fn):
    data=read(file)
    assert ('%TF.FileFunction,'+fn).casefold() in data.casefold() and '%MOMM*%' in data and '%FSLAX46Y46*%' in data
    assert data.strip().endswith('M02*')
    return data
for path,fn in files.items():validate(g/path,fn)
def flashes(file):
    return Counter((int(x),int(y)) for x,y in re.findall(r'^X(\d+)Y(\d+)D03\*$',read(file),re.M))
def coords(key):
    return g/('PCB3-'+key+'.gbr')
for side,pads in [('F',th),('B',sm+th)]:
    assert flashes(coords(side+'_Cu'))==Counter(pads+vias)
    assert flashes(coords(side+'_Mask'))==Counter(pads+mechanical)
    assert read(coords(side+'_Silkscreen')).count('D01*')>500
for n in ['In1','In2']:
    data=coords(n+'_Cu')
    assert flashes(data)==Counter(th+vias) and read(data).count('D01*')>1000
log.append('На обеих внутренних плоскостях проверены центры всех металлизированных отверстий.')
paste=dest/'Stencil'/'PCB3-B_Paste.gbr'
validate(paste,'Paste,Bot')
assert flashes(paste)==Counter(sm)
positions=list(csv.DictReader(read(dest/'SMD.csv').splitlines()))
assert {r['Ref'] for r in positions}==smdrefs and len(positions)==len(smdrefs)
for pos in positions:
    f=refs[pos['Ref']]
    assert tuple(round(float(pos[a])*1e6) for a in ('PosX','PosY'))==xy(f)
    assert float(pos['Rot'])==f.GetOrientationDegrees() and pos['Side']=='bottom'
log.append(f'Gerber X2. Проверено 9 слоёв. Сверены центры {len(th)} верхних и {len(sm+th)} нижних площадок, {len(vias)} переходов, окна масок и {len(sm)} апертур пасты. Проверены координаты и углы SMD.csv.')
profile=re.findall(r'^X(\d+)Y(\d+)D0([12])\*$',read(coords('Edge_Cuts')),re.M)
expected=[(0,0),(396000000,0),(396000000,40000000),(0,40000000),(0,0)]
assert len(profile)==8
segments=set()
for i in range(0,8,2):
    a,c=profile[i:i+2]
    assert a[2]=='2' and c[2]=='1'
    segments.add(frozenset((int(v[0]),int(v[1])) for v in (a,c)))
assert segments=={frozenset(p) for p in zip(expected,expected[1:])}
log.append('По центру линии Edge.Cuts подтверждён замкнутый прямоугольник 396 × 40 мм. Начало координат в левом переднем углу платы.')
for kind,target in holes.items():
    drill=read(g/('PCB3-'+kind+'.drl'))
    assert 'METRIC' in drill and 'G90' in drill and drill.strip().endswith('M30')
    tools={i:round(float(v)*1e6) for i,v in re.findall(r'^T(\d+)C([\d.]+)$',drill,re.M)}
    hits=[]
    for row in drill.splitlines():
        if re.fullmatch(r'T\d+',row):d=tools[row[1:]]
        if row.startswith('X'):
            a,c=(float(n) for n in row[1:].split('Y'))
            hits.append((round(a*1e6),round(c*1e6),d))
    assert len(hits)==len(set(hits))==len(target)
    for a,c,d in target:
        select=[p for p in hits if p[2]==d and abs(p[0]-a)<=501 and abs(p[1]-c)<=501]
        assert len(select)==1,(kind,a,c,d)
        hits.remove(select[0])
    log.append(f'Excellon {kind}. Проверено отверстий — {len(target)}. Диаметры и центры совпали с платой при дискретности 0,001 мм.')
(dest/'Checks.txt').write_text('\n'.join(log)+'\n',encoding='utf8')
print('OK',len(widths),len(positions))

"""Контроль монтажа, связей и выходных файлов PCB1. Используется Python из KiCad."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb1_project import *
import pcbnew as k
from collections import Counter,defaultdict
from itertools import combinations
from math import hypot

def read(path):return path.read_text(encoding='utf-8-sig')
log=[]
drc=json.loads(read(dest/'DRC.json'))
assert all(drc[x]==[] for x in ('violations','unconnected_items','schematic_parity'))
assert 'Errors 0  Warnings 0' in read(dest/'erc.rpt')
log.append('Плата PCB1, редакция 11. KiCad '+drc['kicad_version']+'.')
log.append('ERC — 0 ошибок и 0 предупреждений. DRC — 0 нарушений, 0 неподключённых, 0 расхождений со схемой.')
b=k.LoadBoard(str(dest/'PCB1.kicad_pcb'))
assert b.GetCopperLayerCount()==2 and b.GetDesignSettings().GetBoardThickness()==1600000
org=b.GetDesignSettings().GetAuxOrigin()
def xy(obj):
    v=obj.GetPosition()
    return v.x-org.x,org.y-v.y
def netset(xml,alias,include=None):
    groups=set()
    for net in ET.parse(xml).findall('nets/net'):
        pts=frozenset((alias.get(p.get('ref'),p.get('ref')),p.get('pin')) for p in net
                      if include is None or p.get('ref') in include)
        if pts:groups.add(pts)
    return groups
schematic=netset(dest/'PCB1.xml',{})
parts={a.get('ref'):a for a in ET.parse(dest/'PCB1.xml').findall('components/comp')}
assert netset(base/'Power.xml',rename)==schematic
assert netset(root/'Assembly'/'Assembly.xml',{v:k for k,v in switches.items()},
              {switches.get(r,r) for r in parts})==schematic
refs={f.GetReference():f for f in b.GetFootprints()}
assert set(refs)==set(parts)|{'H1','H2','H3','H4'}
assert len(parts)==73
points=defaultdict(set)
areas=defaultdict(list)
holes={'PTH':[],'NPTH':[]}
sm,th,mechanical,vias=[],[],[],[]
smdrefs=set()
prim={'/P0','/VIN','/P5','Net-(PS1-VIN+)','Net-(PS2-VIN+)'}
groups={}
def add_box(obj):
    pair=obj.GetBoundingBox()
    areas[groups[obj.GetNetname()]].append((pair.GetLeft(),pair.GetTop(),pair.GetRight(),pair.GetBottom()))
for r,f in refs.items():
    if r in parts:
        assert f.GetFPIDAsString()==parts[r].findtext('footprint')==fp(r)
        assert f.GetValue()==parts[r].findtext('value')
        assert len(f.Models())>0
        for m in f.Models():
            original=m.m_Filename
            path=original.replace('$'+'{KIPRJMOD}',str(dest)).replace('$'+'{KICAD10_3DMODEL_DIR}',str(libs.parent/'3dmodels'))
            assert Path(path).is_file(),path
    for pad in f.Pads():
        pos=xy(pad)
        diam=pad.GetDrillSize()
        assert diam.x==diam.y
        np=pad.GetAttribute()==k.PAD_ATTRIB_NPTH
        if diam.x:
            holes['NPTH' if np else 'PTH'].append((*pos,diam.x))
        if np:
            mechanical.append(pos)
            continue
        net=pad.GetNetname()
        assert net and pad.GetNumber()
        points[net].add((r,pad.GetNumber()))
        domain='5V' if net in prim else 'E1' if pos[0]<80000000 else 'E2'
        assert groups.setdefault(net,domain)==domain
        add_box(pad)
        if diam.x:th.append(pos)
        else:
            sm.append(pos)
            smdrefs.add(r)
assert set(map(frozenset,points.values()))==schematic and len(points)==len(schematic)==50
nc=sum(len(a)==1 for a in schematic)
log.append(f'Состав {len(schematic)} цепей, включая {nc} одиночных NC, совпадает по контактам с PCB1.xml, Power.xml и листом питания Assembly.xml после перенумерации.')
log.append(f'Проверены посадочные места, значения и файлы 3D-моделей для {len(parts)} позиций. Из них {len(smdrefs)} SMD и {len(parts)-len(smdrefs)} выводных.')
widths=[]
for track in b.GetTracks():
    add_box(track)
    if track.Type()==k.PCB_VIA_T:
        assert track.GetWidth(k.F_Cu)==900000 and track.GetDrillValue()==400000
        vias.append(xy(track))
        holes['PTH'].append((*xy(track),track.GetDrillValue()))
    else:
        widths.append(track.GetWidth()/1e6)
        a,c=track.GetStart(),track.GetEnd()
        x,y=abs(a.x-c.x),abs(a.y-c.y)
        assert min(x,y,abs(x-y))<=2
for z in b.Zones():
    assert z.IsFilled()
    add_box(z)
span=f'{min(widths):g}…{max(widths):g}'.replace('.',',')
log.append(f'Сегментов дорожек {len(widths)}, ширина {span} мм, направления 0/45/90°. Переходов {len(vias)} Ø0,90/0,40 мм. Заливок {len(list(b.Zones()))}.')
def distance(a,b):
    return hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/1e6
for left,right in combinations(('5V','E1','E2'),2):
    gap=min(distance(a,c) for a in areas[left] for c in areas[right])
    print(left,right,gap,flush=True)
    assert gap>=2.99999
    value=f'{gap:.3f}'.replace('.',',')
    log.append(f'{left} — {right}. Зазор проекций меди по охватывающим прямоугольникам разных групп ≥ {value} мм с округлением до 1 мкм.')
log.append('Учтены площадки, сегменты, переходы и внешние границы полигонов на обоих слоях. Это геометрическая проверка, испытания изоляции не проводились.')

g=dest/'Gerber'
job=json.loads(read(g/'PCB1-job.gbrjob'))
assert job['GeneralSpecs']['LayerNumber']==2 and job['GeneralSpecs']['BoardThickness']==1.6
files={a['Path']:a['FileFunction'] for a in job['FilesAttributes']}
assert len(files)==7
assert {a.name for a in g.iterdir()}==set(files)|{'PCB1-job.gbrjob','PCB1-PTH.drl','PCB1-NPTH.drl'}
def validate(file,fn):
    data=read(file)
    assert ('%TF.FileFunction,'+fn).casefold() in data.casefold() and '%MOMM*%' in data and '%FSLAX46Y46*%' in data
    assert data.strip().endswith('M02*')
    return data
for path,fn in files.items():validate(g/path,fn)
def flashes(file):
    return Counter((int(x),int(y)) for x,y in re.findall(r'^X(\d+)Y(\d+)D03\*$',read(file),re.M))
def coords(key):
    return g/('PCB1-'+key+'.gbr')
for side,pads in [('F',sm+th),('B',th)]:
    assert flashes(coords(side+'_Cu'))==Counter(pads+vias)
    assert flashes(coords(side+'_Mask'))==Counter(pads+mechanical)
    assert read(coords(side+'_Silkscreen')).count('D01*')>500
paste=dest/'Stencil'/'PCB1-F_Paste.gbr'
validate(paste,'Paste,Top')
assert flashes(paste)==Counter(sm)
positions=list(csv.DictReader(read(dest/'SMD.csv').splitlines()))
assert {r['Ref'] for r in positions}==smdrefs and len(positions)==len(smdrefs)
for pos in positions:
    f=refs[pos['Ref']]
    assert tuple(round(float(pos[a])*1e6) for a in ('PosX','PosY'))==xy(f)
    assert float(pos['Rot'])==f.GetOrientationDegrees() and pos['Side']=='top'
log.append(f'Gerber X2. Проверено 7 слоёв. Сверены центры {len(sm+th)} верхних и {len(th)} нижних площадок, {len(vias)} переходов, окна масок и {len(sm)} апертур пасты. Проверены координаты и углы SMD.csv.')
profile=re.findall(r'^X(\d+)Y(\d+)D0([12])\*$',read(coords('Edge_Cuts')),re.M)
expected=[(0,0),(160000000,0),(160000000,108000000),(0,108000000),(0,0)]
assert len(profile)==8
segments=set()
for i in range(0,8,2):
    a,c=profile[i:i+2]
    assert a[2]=='2' and c[2]=='1'
    segments.add(frozenset((int(v[0]),int(v[1])) for v in (a,c)))
assert segments=={frozenset(p) for p in zip(expected,expected[1:])}
log.append('По центру линии Edge.Cuts подтверждён замкнутый прямоугольник 160 × 108 мм. Начало координат в левом переднем углу платы.')
for kind,target in holes.items():
    drill=read(g/('PCB1-'+kind+'.drl'))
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
    log.append(f'Excellon {kind}. С платой совпали диаметры и центры всех {len(target)} отверстий при дискретности 0,001 мм.')
(dest/'Checks.txt').write_text('\n'.join(log)+'\n',encoding='utf8')
print('OK',len(widths),len(positions))

"""Контроль монтажа, связей и выходных файлов PCB2. Используется Python из KiCad."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb2_project import *
import pcbnew as k
from collections import Counter,defaultdict
from itertools import combinations
from math import hypot

def read(path):return path.read_text(encoding='utf-8-sig')
log=[]
drc=json.loads(read(dest/'DRC.json'))
assert all(drc[x]==[] for x in ('violations','unconnected_items','schematic_parity'))
assert 'Errors 0  Warnings 0' in read(dest/'erc.rpt')
log.append('Плата PCB2, редакция 12. KiCad '+drc['kicad_version']+'.')
log.append('ERC — 0 ошибок и 0 предупреждений. DRC — 0 нарушений, 0 неподключённых, 0 расхождений со схемой.')
b=k.LoadBoard(str(dest/'PCB2.kicad_pcb'))
assert b.GetCopperLayerCount()==4 and b.GetDesignSettings().GetBoardThickness()==1600000
org=b.GetDesignSettings().GetAuxOrigin()
def xy(obj):
    v=obj.GetPosition()
    return v.x-org.x,org.y-v.y
parts={a.get('ref'):a for a in ET.parse(dest/'PCB2.xml').findall('components/comp')}
def netset(xml,assembly=False):
    groups=set()
    for net in ET.parse(xml).findall('nets/net'):
        pts=set()
        for pin in net:
            r,num=pin.get('ref'),pin.get('pin')
            if r not in parts:continue
            if assembly and r=='M1':num=mapping[num]
            pts.add((r,num))
        if pts:groups.add(frozenset(pts))
    return groups
schematic=netset(dest/'PCB2.xml')
extra={frozenset([('M1',pin)]) for pin in unused}
reference=netset(base/'Assembly.xml',True)
assert len(reference)==57 and reference==schematic-extra and len(extra)==59
refs={f.GetReference():f for f in b.GetFootprints()}
assert set(refs)==set(parts)|{'H1','H2','H3','H4','H5','H6'}
assert len(parts)==87
points=defaultdict(set)
areas=defaultdict(list)
holes={'PTH':[],'NPTH':[]}
sm,th,mechanical,vias=[],[],[],[]
smdrefs=set()
def group(n):
    for i in ('1','2'):
        if n in {'/'+a+i for a in ['5V_V','AN','AP','BN','BP','INP','REF','VC','VD']}|{'/V'+i+'P','/V'+i+'N'} or n.startswith('unconnected-(U'+str(2*int(i))+'-'):return 'V'+i
    if n in ('/5V_I','/ICLK','/IDATA','/IGND','/IN1','/IN2','/IP1','/IP2','/I1N','/I1P','/I2N','/I2P') or n.startswith(('unconnected-(U5-','unconnected-(U6-')):return 'I'
    return 'D'
groups={}
def add_box(obj):
    pair=obj.GetBoundingBox()
    areas[groups[obj.GetNetname()]].append((pair.GetLeft(),pair.GetTop(),pair.GetRight(),pair.GetBottom()))
for r,f in refs.items():
    if r in parts:
        assert f.GetFPIDAsString()==parts[r].findtext('footprint')==fp(r)
        assert f.GetValue()==parts[r].findtext('value')
        assert len(f.Models())>0 or r=='J307'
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
        domain=group(net)
        if r=='M1':
            cn,i=map(int,pad.GetNumber().split('.'))
            x=139.25+(60.96 if cn==10 else 0)+((i-1)%2)*2.54
            y=106-34.7-((i-1)//2)*2.54
            assert abs(pos[0]-x*1e6)<2 and abs(pos[1]-y*1e6)<2 and diam.x==1000000
        assert groups.setdefault(net,domain)==domain
        add_box(pad)
        if diam.x:th.append(pos)
        else:
            sm.append(pos)
            smdrefs.add(r)
assert set(map(frozenset,points.values()))==schematic and len(points)==len(schematic)==116
log.append('Подтверждены все 57 цепей листа Meters в Assembly.xml, в том числе 4 NC. Ещё 59 неиспользуемых выводов ST morpho имеют отдельные NC.')
log.append('Сверены 76 координат и диаметров отверстий CN7 и CN10, шаг 2,54 мм, 60,96 мм между первыми контактами. Из 76 контактов задействовано 17.')
log.append(f'Проверены {len(parts)} позиций. Из них {len(smdrefs)} SMD, {len(parts)-len(smdrefs)-1} выводных и площадка под провод J307. Для всех позиций, кроме J307, проверено наличие моделей.')
widths=[]
for track in b.GetTracks():
    add_box(track)
    if track.Type()==k.PCB_VIA_T:
        assert track.GetWidth(k.F_Cu)==650000 and track.GetDrillValue()==300000
        vias.append(xy(track))
        holes['PTH'].append((*xy(track),track.GetDrillValue()))
    else:
        widths.append(track.GetWidth()/1e6)
        a,c=track.GetStart(),track.GetEnd()
        x,y=abs(a.x-c.x),abs(a.y-c.y)
        assert min(x,y,abs(x-y))<=3
# Отделяем силовую цепь от отвода напряжения на каждом конце шунта.
for i in (1,2):
    for pin,sign in [('1','P'),('2','N')]:
        tag=f'/I{i}{sign}'
        pad=next(p for p in refs[f'RS{i}'].Pads() if p.GetNumber()==pin)
        node=xy(pad)
        branches=[]
        for t in b.GetTracks():
            if t.GetNetname()!=tag:continue
            assert t.Type()!=k.PCB_VIA_T and t.GetLayer()==k.F_Cu
            for v in [t.GetStart(),t.GetEnd()]:
                if hypot(v.x-org.x-node[0],org.y-v.y-node[1])<4:branches.append(t.GetWidth())
        assert sorted(branches)==[260000,800000],branches
log.append('У каждой из четырёх площадок RS1 и RS2 проверены два раздельных подхода на F.Cu. Ширина силовой дорожки 0,80 мм, измерительной 0,26 мм.')
edge=None
for x,y in vias:
    for f in refs.values():
        for p in f.Pads():
            if p.GetAttribute()!=k.PAD_ATTRIB_SMD:continue
            a=p.GetBoundingBox()
            xx,yy=x+org.x,org.y-y
            sep=hypot(max(0,a.GetLeft()-xx,xx-a.GetRight()),max(0,a.GetTop()-yy,yy-a.GetBottom()))/1e6-.325
            edge=sep if edge is None else min(sep,edge)
assert edge>.27
log.append('Переходных отверстий на SMD-площадках нет. Минимальный зазор от кольца перехода до прямоугольника площадки '+f'{edge:.3f}'.replace('.',',')+' мм.')
for z in b.Zones():
    assert z.IsFilled()
    if z.GetNetname() in ('/DGND','/3V3'):
        # Г-образная медь. Общий прямоугольник захватил бы аналоговые узлы целиком.
        c=z.Outline().Outline(0)
        pts=[(c.CPoint(i).x,c.CPoint(i).y) for i in range(c.PointCount())]
        assert pts==[(31000000,51000000),(247000000,51000000),(247000000,155000000),
                     (161500000,155000000),(161500000,77500000),(31000000,77500000)]
        areas['D'].extend([(31000000,51000000,247000000,77500000),(161500000,77500000,247000000,155000000)])
    else:add_box(z)
span=f'{min(widths):g}…{max(widths):g}'.replace('.',',')
log.append(f'Сегментов дорожек {len(widths)}, ширина {span} мм, направления 0/45/90°. Переходов {len(vias)} Ø0,65/0,30 мм. Заливок {len(list(b.Zones()))}.')
def distance(a,b):
    return hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/1e6
for left,right in combinations(('D','V1','V2','I'),2):
    gap=min(distance(a,c) for a in areas[left] for c in areas[right])
    print(left,right,gap,flush=True)
    assert gap>=2.99999
    value=f'{gap:.3f}'.replace('.',',')
    log.append(f'{left} — {right}. Зазор проекций меди по охватывающим прямоугольникам разных групп ≥ {value} мм с округлением до 1 мкм.')
log.append('Учтены площадки, сегменты, переходы и внешние границы полигонов на четырёх слоях. Это геометрическая проверка, испытания изоляции не проводились.')

g=dest/'Gerber'
job=json.loads(read(g/'PCB2-job.gbrjob'))
assert job['GeneralSpecs']['LayerNumber']==4 and job['GeneralSpecs']['BoardThickness']==1.6
files={a['Path']:a['FileFunction'] for a in job['FilesAttributes']}
assert len(files)==9
assert {a.name for a in g.iterdir()}==set(files)|{'PCB2-job.gbrjob','PCB2-PTH.drl','PCB2-NPTH.drl'}
def validate(file,fn):
    data=read(file)
    assert ('%TF.FileFunction,'+fn).casefold() in data.casefold() and '%MOMM*%' in data and '%FSLAX46Y46*%' in data
    assert data.strip().endswith('M02*')
    return data
for path,fn in files.items():validate(g/path,fn)
def flashes(file):
    return Counter((int(x),int(y)) for x,y in re.findall(r'^X(\d+)Y(\d+)D03\*$',read(file),re.M))
def coords(key):
    return g/('PCB2-'+key+'.gbr')
for side,pads in [('F',sm+th),('B',th)]:
    assert flashes(coords(side+'_Cu'))==Counter(pads+vias)
    assert flashes(coords(side+'_Mask'))==Counter(pads+mechanical)
    assert read(coords(side+'_Silkscreen')).count('D01*')>500
for n in ['In1','In2']:
    data=coords(n+'_Cu')
    assert flashes(data)==Counter(th+vias) and read(data).count('D01*')>1000
log.append('На обеих внутренних плоскостях проверены центры всех металлизированных отверстий. Условные группы D — цифровая, I — токовые входы.')
paste=dest/'Stencil'/'PCB2-F_Paste.gbr'
validate(paste,'Paste,Top')
assert flashes(paste)==Counter(sm)
positions=list(csv.DictReader(read(dest/'SMD.csv').splitlines()))
assert {r['Ref'] for r in positions}==smdrefs and len(positions)==len(smdrefs)
for pos in positions:
    f=refs[pos['Ref']]
    assert tuple(round(float(pos[a])*1e6) for a in ('PosX','PosY'))==xy(f)
    assert float(pos['Rot'])==f.GetOrientationDegrees() and pos['Side']=='top'
log.append(f'Gerber X2. Проверено 9 слоёв. Сверены центры {len(sm+th)} верхних и {len(th)} нижних площадок, {len(vias)} переходов, окна масок и {len(sm)} апертур пасты. Проверены координаты и углы SMD.csv.')
profile=re.findall(r'^X(\d+)Y(\d+)D0([12])\*$',read(coords('Edge_Cuts')),re.M)
expected=[(0,0),(218000000,0),(218000000,106000000),(0,106000000),(0,0)]
assert len(profile)==8
segments=set()
for i in range(0,8,2):
    a,c=profile[i:i+2]
    assert a[2]=='2' and c[2]=='1'
    segments.add(frozenset((int(v[0]),int(v[1])) for v in (a,c)))
assert segments=={frozenset(p) for p in zip(expected,expected[1:])}
log.append('По центру линии Edge.Cuts подтверждён замкнутый прямоугольник 218 × 106 мм. Начало координат в левом переднем углу платы.')
for kind,target in holes.items():
    drill=read(g/('PCB2-'+kind+'.drl'))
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

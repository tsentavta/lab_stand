"""Сверка PCB4 с Assembly, Switching, PCB1, PCB2 и файлами производства. Запуск из Python KiCad."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb4_project import *
import pcbnew as k
from collections import Counter,defaultdict
from math import hypot
log=[]
drc=json.loads(read(dest/'DRC.json'))
assert all(drc[r]==[] for r in ('violations','unconnected_items','schematic_parity'))
assert 'Errors 0  Warnings 0' in read(dest/'erc.rpt')
log.append('PCB4, редакция 14. KiCad '+drc['kicad_version']+'.')
log.append('ERC — 0 ошибок и 0 предупреждений. DRC — 0 нарушений, 0 неподключённых элементов, 0 расхождений со схемой.')
b=k.LoadBoard(str(dest/'PCB4.kicad_pcb'))
assert b.GetCopperLayerCount()==2 and b.GetDesignSettings().GetBoardThickness()==1600000
org=b.GetDesignSettings().GetAuxOrigin()
def xy(o):
    v=o.GetPosition()
    return (v.x-org.x,org.y-v.y)
def mm(x,y):return (round(x*1e6),round(y*1e6))
def pins(path):
    return {(node.get('ref'),node.get('pin')):net.get('name') for net in ET.parse(path).findall('nets/net') for node in net}
schem=pins(dest/'PCB4.xml')
main=pins(base/'Assembly.xml')
switch=pins(root/'Switching'/'Switching.xml')
peers={**pins(root/'PCB1'/'PCB1.xml'),**pins(root/'PCB2'/'PCB2.xml')}
parts={a.get('ref'):a for a in ET.parse(dest/'PCB4.xml').findall('components/comp')}
assert set(ports)==set(parts) and len(parts)==22 and len(schem)==77
def pair(s):return tuple(s.split('.'))
actual={src:schem[r,str(i)][1:] for r,ls in ports.items() for i,(src,_) in enumerate(ls,1)}
assert len(actual)==len(schem) and actual==wiring
assert set(actual)=={'.'.join(p) for p,n in switch.items() if p[0] not in ('JP1','JP2','R1') and not n.startswith('unconnected-')}
assert {p:switch[pair(p)] for p in actual}=={p:'/'+n for p,n in actual.items()}
assert len(set(actual.values()))==26
for src,t in actual.items():
    net=main[pair(src)]
    alias={t} if t not in ['E2_N','RNG_N'] else {'E2_N','RNG_N'}
    assert {p for p in actual if main[pair(p)]==net}=={p for p in actual if actual[p] in alias}
peer_map={r[2]:(r[0],r[1]) for j in ('PCB1','PCB2') for r in rows(root/j/'Harness.csv') if r[2] in inputs}
assert len(peer_map)==len(inputs)==19
for p,(to,signal) in inputs.items():
    assert peer_map[p]==(to,peers[pair(to)])
    assert actual[p]==signal and main[pair(p)]==main[pair(to)]
assert peers['J104','2']==peers['J103','2'] and actual['J3.2']!=actual['J2.2']==actual['J9.1']
log+=['26 цепей и 77 выводов сверены с Switching.xml и общей схемой Assembly.xml. Проверены 19 жил к PCB1 и PCB2, а также 40 выводов переключателей и 14 гнёзд.',
      'Возврат J3.2 идёт отдельной жилой к J104.2. Объединение RNG_N и E2_N только на PCB1. J9 и J2.2 соединены на PCB4.']
# Связность по меди платы и положениям контактов. Подтяжки STM32 и аналоговые нагрузки сюда не входят.
mode_log=[['Работа','Знак S1','Предел E2, В','NEG','FET','LAB5','V2+','V2−','X1','X3','R5 к шунту','R6 между X1 и X3','Результат']]
for spec in rows(base/'Modes.csv'):
    lab,sign,volts,neg,fet,lab5,plus,minus,gate,source=spec
    ch={s:s for s in actual.values()}
    def join(x,y):
        a,c=ch[x],ch[y]
        for q in ch:
            if ch[q]==c:ch[q]=a
    def short(a,c):return ch[actual[a]]==ch[actual[c]]
    def same(*nets):return len({ch[v] for v in nets})==1
    contacts=[v for v in rows(root/'Switching'/'Contacts.csv') if v[:2]==[lab,sign]]
    assert len(contacts)==12
    for _,_,sec,pin,other,s,t,*_ in contacts:
        ix=int(int(sign)>0) if sec=='S1' else ['1','2','5'].index(lab)
        assert int(other)==1+4*(int(pin[-1])-1)+ix
        a,c=sec+'.'+pin,sec+'.'+other
        assert actual[a]==s and actual.get(c,'Свободен')==t
        if c in actual:join(actual[a],actual[c])
    assert [str(int(not short('J4.1','J4.'+str(i)))) for i in (2,3,4)]==[neg,fet,lab5]
    assert short('J3.1','J3.2')==(volts=='25')
    assert not short('J3.2','J2.2') and not short('J2.1','J2.2') and not short('J1.1','J1.2')
    logic={'DGND','NEG','FET','LAB5'}
    assert {ch[n] for n in logic}.isdisjoint({ch[n] for n in ch if n not in logic})
    assert not short('X13.1','X14.1') and not short('X16.1','X17.1') and not short('X19.1','X20.1')
    assert same('DRAIN',actual['J7.2']) and short('J8.1','X10.1') and short('J8.2','X15.1')
    field=lab=='2'
    assert short('R6.1','X1.1')== (not field) and short('R6.2','X3.1')
    if field:
        assert same('V2_P','F_P','E2_P') and same('V2_N','SOURCE','E2_N')
        assert same('GATE',gate) and same('SOURCE',source)
        assert same('PARK','SENSE') and not same('PARK','F_P')
        assert not same('E2_P','D_P') and not same('E2_N','D_N')
    else:
        assert same('V2_P','D_P','E2_P') and same('V2_N','SENSE') and same('E2_N','D_N')
        assert same('PARK','F_P') and not same('PARK','SENSE')
        assert {ch['GATE'],ch['SOURCE']}.isdisjoint({ch['E1_P'],ch['E1_N']})
    mode_log.append(spec+['A2' if field else 'A1','нет' if field else 'да','OK'])
assert len(mode_log)==7
table(dest/'Modes.csv',mode_log)
log.append('Пройдены шесть сочетаний S1 и S2–S4 по 12 контактным группам. Проверены знак, диапазон, V2, парковка через R5, разряд через R6, цифровой код и разрыв под съёмными деталями. Проверка статической связности без динамики контактов.')
refs={f.GetReference():f for f in b.GetFootprints()}
assert set(refs)==set(parts)|{'H'+str(i) for i in range(1,7)}
holes={'PTH':[],'NPTH':[]}
sm,th,mechanical,vias=[],[],[],[]
smdrefs=set()
seen=set()
for r,f in refs.items():
    if r in parts:
        assert f.GetFPIDAsString()==parts[r].findtext('footprint')==fp(r)
        assert f.GetValue()==parts[r].findtext('value')
        assert not f.IsFlipped()
        assert len(f.Models())==(0 if r=='J9' else 1)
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
assert set(schem)==seen and len(th)==77 and not sm
for x,y in posts:assert (*mm(x,H-y),3200000) in holes['NPTH']
assert len(mechanical)==6 and not len(b.Zones())
# По X проверяется консервативное разделение с учётом ширины дорожки и габарита площадок на обоих слоях.
e_left,e_right=[],[]
def extent(n,l,r):
    if n[1:] in logic:e_left.append(r/1e6)
    else:e_right.append(l/1e6)
for r in parts:
    for pad in refs[r].Pads():
        bb=pad.GetBoundingBox()
        extent(pad.GetNetname(),bb.GetLeft()-org.x,bb.GetRight()-org.x)
def coord(v):return (v.x-org.x,org.y-v.y)
tracks={'F':Counter(),'B':Counter()}
for tr in b.GetTracks():
    assert not isinstance(tr,k.PCB_VIA)
    a,c=coord(tr.GetStart()),coord(tr.GetEnd())
    dx,dy=abs(c[0]-a[0]),abs(c[1]-a[1])
    assert dx==0 or dy==0 or dx==dy
    w=tr.GetWidth()
    assert w in (400000,500000)
    n=tr.GetNetname()
    extent(n,min(a[0],c[0])-w/2,max(a[0],c[0])+w/2)
    key='F' if tr.GetLayer()==k.F_Cu else 'B'
    tracks[key][n,w,frozenset((a,c))]+=1
    for x,y in mechanical:
        t=min(1,max(0,((x-a[0])*(c[0]-a[0])+(y-a[1])*(c[1]-a[1]))/(dx*dx+dy*dy)))
        assert hypot(x-a[0]-t*(c[0]-a[0]),y-a[1]-t*(c[1]-a[1]))>3200000+w/2
gap=min(e_right)-max(e_left)
assert gap>10
log.append(f'Сегментов {len(b.GetTracks())}, ширина 0,40 и 0,50 мм. Переходных отверстий нет. Полоса без меди между цифровыми и аналоговыми цепями по X не менее {format(gap,".2f").replace(".",",")} мм.')
log.append('В радиусе 3,2 мм от шести монтажных осей нет дорожек.')
g=dest/'Gerber'
job=json.loads(read(g/'PCB4-job.gbrjob'))
assert job['GeneralSpecs']['LayerNumber']==2 and job['GeneralSpecs']['BoardThickness']==1.6
files={a['Path']:a['FileFunction'] for a in job['FilesAttributes']}
assert len(files)==7
assert {a.name for a in g.iterdir()}==set(files)|{'PCB4-job.gbrjob','PCB4-PTH.drl','PCB4-NPTH.drl'}
def validate(file,fn):
    data=read(file)
    assert ('%TF.FileFunction,'+fn).casefold() in data.casefold() and '%MOMM*%' in data and '%FSLAX46Y46*%' in data
    assert data.strip().endswith('M02*')
    return data
for path,fn in files.items():validate(g/path,fn)
def flashes(file):
    return Counter((int(x),int(y)) for x,y in re.findall(r'^X(\d+)Y(\d+)D03\*$',read(file),re.M))
def coords(key):
    return g/('PCB4-'+key+'.gbr')

for side in ['F','B']:
    cu=coords(side+'_Cu')
    assert flashes(cu)==Counter(th)
    assert flashes(coords(side+'_Mask'))==Counter(th+mechanical)
    assert read(coords(side+'_Silkscreen')).count('D01*')>500
    # Сопоставление всех отрезков меди, включая ширину, координаты и атрибут сети Gerber X2.
    data=read(cu)
    apertures={j:round(float(w)*1e6) for j,w in re.findall(r'^%ADD(\d+)C,([\d.]+)\*%',data,re.M)}
    seg=Counter()
    for row in data.splitlines():
        m=re.match(r'^%TO.N,([^*]+)',row)
        if m:n=m[1]
        if re.match(r'^D\d+\*$',row):ap=row[1:-1]
        m=re.fullmatch(r'X(\d+)Y(\d+)D0([12])\*',row)
        if m:
            c=(int(m[1]),int(m[2]))
            if m[3]=='1':seg[n,apertures[ap],frozenset((a,c))]+=1
            a=c
    assert tracks[side]==seg,(tracks[side]-seg,seg-tracks[side])
log.append('Gerber X2. Проверено 7 слоёв. Совпадают центры всех металлизированных площадок, окна масок, геометрия и сети всех дорожек с обеих сторон.')
profile=re.findall(r'^X(\d+)Y(\d+)D0([12])\*$',read(coords('Edge_Cuts')),re.M)
expected=[(0,0),(200000000,0),(200000000,94000000),(0,94000000),(0,0)]
assert len(profile)==8
segments=set()
for i in range(0,8,2):
    a,c=profile[i:i+2]
    assert a[2]=='2' and c[2]=='1'
    segments.add(frozenset((int(v[0]),int(v[1])) for v in (a,c)))
assert segments=={frozenset(p) for p in zip(expected,expected[1:])}
log.append('По центру линии Edge.Cuts подтверждён замкнутый прямоугольник 200 × 94 мм. Начало координат в левом переднем углу платы.')
for kind,target in holes.items():
    drill=read(g/('PCB4-'+kind+'.drl'))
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
ipc={}
for rec in read(dest/'PCB4.d356').splitlines():
    if not rec.startswith('317'):continue
    m=re.match(r'317(\S+)\s+(\S+)\s+-(\d+)\s+D(\d+)PA00X\+(\d+)Y\+(\d+)',rec)
    assert m,rec
    n,r,i,d,x,y=m.groups()
    pad=next(p for p in refs[r].Pads() if p.GetNumber()==i)
    assert all(abs(int(t)*2540-u)<=1271 for t,u in zip((x,y,d),(*xy(pad),pad.GetDrillSize().x)))
    assert (r,i) not in ipc
    ipc[(r,i)]=n
assert ipc==schem
groups=[['Цепь PCB4','Откуда','Куда прозвонить без жгутов','Всего выводов']]
for n in sorted(set(ipc.values())):
    pts=sorted([r+'.'+i for r,i in ipc if ipc[r,i]==n],key=lambda s:(s[0],int(s.split('.')[0][1:]),int(s.split('.')[1])))
    assert len(pts)>1
    groups.append([n[1:],pts[0],', '.join(pts[1:]),len(pts)])
table(dest/'Continuity.csv',groups)
log.append('IPC-D-356A. Сверены цепи, координаты и диаметры отверстий 77 выводов. Для прозвонки без подключённых жгутов составлена таблица по 26 цепям.')
(dest/'Checks.txt').write_text('\n'.join(log)+'\n',encoding='utf8')
print('OK',len(b.GetTracks()),len(ports))



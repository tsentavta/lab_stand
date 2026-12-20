"""Верификация платы и распайки выносных индикаторов, комплект редакции 16."""
from compact_project import *
import csv,zipfile
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f,delimiter=';'))[1:]
def table(name,lines):
    with (dest/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,delimiter=';',lineterminator='\n').writerows(lines)
def groups(tree):
    return {n.get('name'):frozenset(p.get('ref')+'.'+p.get('pin') for p in n) for n in tree.findall('nets/net')}
def diagram(loom):
    # Номера на экране читаются в обратном порядке относительно списка жил.
    data=['<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="690" viewBox="0 0 1180 690">',
          '<rect width="1180" height="690" fill="#f3f6f7"/>',
          '<g font-family="Arial, sans-serif" fill="#17344a">']
    def text(x,y,t,z=18,weight=400,color='#17344a',align='start'):
        data.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{z}" font-weight="{weight}" text-anchor="{align}">{t}</text>')
    def box(x,y,w,h,c,r=6):
        data.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')
    text(42,52,'Подключение четырёх индикаторов OLED',32,700)
    text(1136,50,'COMPACT   /   16',18,700,'#086d72','end')
    for i in range(4):
        ch,j,ds,*_=loom[1+i*7]
        x=42+i*277
        box(x,78,265,54,'#17344a')
        text(x+16,113,ch,23,700,'#95efe1')
        text(x+77,112,j.split('.')[0]+'   →   '+ds.split('.')[0],21,600,'white')
    box(42,153,666,442,'white')
    text(66,191,'Один жгут на каждый модуль',22,700)
    text(66,224,'Плата · XHP-7, 2,50 мм',16,600,'#40627b')
    text(684,224,'Модуль · гнездо 1×7, 2,54 мм',16,600,'#40627b','end')
    colors=['#c43438','#24374b','#1369ac','#c2760e','#6939a1','#087f79','#624233']
    for i,(_,a,b,pad,sig,*_) in enumerate(loom[1:8]):
        y=261+i*45
        col=colors[i]
        text(66,y+6,'CS' if i==4 else sig,19,600)
        text(684,y+6,pad,19,600,'#17344a','end')
        box(189,y-2,372,4,col,0)
        for x,t in [(189,a),(561,b)]:
            box(x-15,y-15,30,30,col)
            text(x,y+6,t.split('.')[1],18,700,'white','middle')
    text(66,571,'Цвета условные. Контакт 5 каждого жгута имеет свою линию CS.',16)
    box(727,153,411,442,'white')
    text(749,191,'Вид со стороны экрана',22,700)
    text(749,224,'Waveshare 0,96″ D   /   SSD1315',17)
    box(756,254,354,224,'#133b53',12)
    for i,row in enumerate(loom[1:8]):
        x=1080-49*i
        text(x,281,row[3],15,600,'white','middle')
        box(x-13,292,26,26,colors[i],4)
        text(x,311,str(i+1),17,700,'white','middle')
    box(789,336,287,125,'#071e31',4)
    text(932,410,'128 × 64',26,600,'#99f5ea','middle')
    text(749,518,'VCC справа у края модуля.',19,700,'#aa3538')
    text(749,550,'С тыльной стороны порядок обратный.',16)
    text(749,573,'Сверить надписи на конкретном OLED.',16)
    text(42,643,'При отключённом питании прозвонить каждую жилу по номерам. Питание OLED от платы — 3,3 В.',19,600)
    write(dest/'OLED.svg','\n'.join(data+['</g></svg>','']))

def check():
    out=ET.parse(dest/'Compact.xml')
    now=groups(out)
    net={pin:name for name,pins in now.items() for pin in pins}
    parts={c.get('ref'):c for c in out.findall('components/comp')}
    # На каждом выходе проверяем обе стороны последовательного резистора,
    # затем сворачиваем его для сравнения с редакцией 15.
    previous=ET.parse(base/'Mono.xml')
    old_groups=groups(previous)
    orig={pin:name for name,pins in old_groups.items() for pin in pins}
    oldparts={c.get('ref'):c for c in previous.findall('components/comp')}
    for r,comp in oldparts.items():
        if r=='J401':continue
        assert comp.findtext('value').split()==parts[r].findtext('value').split(),r
        if not r.startswith('DS'):
            assert comp.findtext('footprint')==parts[r].findtext('footprint'),r
    previous_nodes={p for p in orig if not p.startswith('J401.')}
    normalized={p:net[p] for p in previous_nodes}
    harness=[['Контакт на плате','Цепь','Внешний контакт','Назначение','Разъём']]+rows(base/'Harness.csv')
    for pin,name,*_ in harness[1:]:assert net[pin]==name
    loom=[['Канал','Вывод платы','Контакт модуля','Функция','Сигнал у STM32','Резистор','Цепь разъёма']]
    additions=set()
    for i,ch in enumerate(['V1','V2','A1','A2'],1):
        ds,j=f'DS{i}',f'J{401+i}'
        assert parts[ds].findtext('footprint') in ('',None)
        assert parts[ds].find('property[@name="exclude_from_board"]') is not None,ds
        additions.add(j)
        for p,func in enumerate(['VCC','GND','DIN','CLK','CS','DC','RES'],1):
            a,b=f'{j}.{p}',f'{ds}.{p}'
            assert net[a]==net[b]
            sig=orig[b]
            r=''
            if p>2:
                r=f'R{401+5*(i-1)+p-3}'
                additions.add(r)
                assert parts[r].findtext('value')=='33'
                assert net[r+'.1']==sig and now[net[a]]=={a,b,r+'.2'}
                normalized[b]=net[r+'.1']
            else:assert net[a]==sig
            harness.append([a,net[a],b,ch+' / '+func,'XHP-7 → 1×7, шаг 2,54 мм'])
            loom.append([ch,a,b,func,sig,r,net[a]])
    assert len(loom)==29 and len(harness)==99
    assert parts.keys()==(oldparts.keys()-{'J401'})|additions
    grouped={}
    for p,n in normalized.items():grouped.setdefault(n,set()).add(p)
    assert {frozenset(g) for g in grouped.values()}=={g & previous_nodes for g in old_groups.values()}
    assert len({net[p] for p in ['J101.2','J301.2','J102.2','J103.2','J304.2']})==5
    table('OLED',loom)
    diagram(loom)
    table('Harness',harness)
    probes=[['Площадка','Порт на схеме','Цепь','Связь']]
    for pin,port,name,note in rows(base/'Probes.csv'):
        if port.startswith('J401.'):port,note='Display','Контроль до резисторов'
        assert net[pin]==name
        probes.append([pin,port,name,note])
    table('Probes',probes)
    smd={r['Ref'] for r in csv.DictReader(read(dest/'SMD.csv').splitlines())}
    bom=[['Позиция','Тип или номинал','Количество','Монтаж','Сторона','Посадочное место KiCad','Примечание']]
    for row in rows(base/'BOM.csv'):
        ref=row[0]
        if ref.startswith('DS'):continue
        if ref in ['C3','C4','C5','C6']:row[-1]='На плате у J'+str(399+int(ref[1]))
        bom.append(row)
    for r in sorted(additions):
        c=parts[r]
        val,kind=('33 Ом, 1 %, 0805','SMD') if r.startswith('R') else ('JST B7B-XH-A','THT')
        bom.append([r,val,1,kind,'F',c.findtext('footprint'),c.findtext("fields/field[@name='Описание']")])
    assert {r[0] for r in bom[1:]}==parts.keys()-ports-tests.keys()
    assert {r[0] for r in bom[1:] if r[3]=='SMD'}==smd
    table('BOM',bom)
    table('Mounting',[['Опора','X от левой кромки, мм','Y от верхней кромки, мм','Отверстие, мм']]+
          [[f'H{i}',x,y,3.2] for i,(x,y) in enumerate([(5,5),(132,5),(213,5),(293,31),(5,101),(130,101),(5,174),(130,174),(186,174),(292,174)],1)])
    drc=json.loads(read(dest/'DRC.json'))
    assert not any(drc[k] for k in ['violations','unconnected_items','schematic_parity'])
    assert 'Errors 0  Warnings 0' in read(dest/'erc.rpt')
    gerber=dest/'Gerber'
    assert len(list(gerber.glob('*.gbr')))==9 and len(list(gerber.glob('*.drl')))==2
    for p in gerber.glob('*.gbr'):assert read(p).strip().endswith('M02*')
    for p in gerber.glob('*.drl'):assert read(p).strip().endswith('M30')
    # Размер по осям контура. Ширина линии 0,05 мм входит в габарит .gbrjob.
    profile=read(gerber/'Compact-Edge_Cuts.gbr')
    pts=[(int(x)/1e6,int(y)/1e6) for x,y in re.findall(r'X(\d+)Y(\d+)D0[12]\*',profile)]
    corners=[(0,0),(300,0),(300,180),(0,180)]
    assert {frozenset(pts[i:i+2]) for i in range(0,len(pts),2)}=={frozenset((corners[i-1],corners[i])) for i in range(4)}
    holes=read(gerber/'Compact-NPTH.drl')
    assert 'T2C3.200' in holes
    drill={(float(x),float(y)) for x,y in re.findall(r'X([\d.]+)Y([\d.]+)',holes.split('\nT2\n')[1])}
    assert drill=={(float(r[1]),180-float(r[2])) for r in rows(dest/'Mounting.csv')}
    assert len(drill)==10
    from math import hypot
    from collections import Counter
    lengths=Counter()
    for block in read(dest/'Compact.kicad_pcb').split('\n\t(segment\n')[1:]:
        data=block.split('\n\t)')[0]
        start,end=re.findall(r'\((?:start|end) ([\d.]+) ([\d.]+)\)',data)
        x,y=map(float,start)
        a,b=map(float,end)
        lengths[re.search(r'\(net "([^"]+)"\)',data)[1]]+=hypot(x-a,y-b)
    assert lengths['MOSI']>0 and lengths['SCK']>0
    report=[f'KiCad {drc["kicad_version"]}. ERC и DRC без ошибок и предупреждений, 0 неподключённых контактов и 0 расхождений платы со схемой.',
            f'Сверены {len(previous_nodes)} выводов исходной схемы Mono без удалённого порта J401. В {len(grouped)} группах цепей нет расхождений после учёта 20 добавленных резисторов.',
            'По схеме проверены 28 соединений J402–J405 с DS1–DS4, номиналы и обе стороны R401–R420. У DS1–DS4 нет посадочных мест на плате.',
            'P0, DGND, E1_N, E2_N и V2_N разделены. Цепи всех прежних 70 внешних контактов сохранены.',
            f'Позиций на плате по BOM — {len(bom)-1}, из них {len(smd)} SMD. Отдельно 10 групп контрольных площадок. Внешних контактов в Harness.csv — {len(harness)-1}.',
            'Комплект содержит 9 файлов Gerber, PTH и NPTH. Проверены контур 300 × 180 мм и 10 координат отверстий Ø3,2 в Excellon.',
            f'Суммарная длина дорожек до резисторов с учётом отводов, без вертикальных участков и кабелей. SCK {lengths["SCK"]:.1f} мм, MOSI {lengths["MOSI"]:.1f} мм.',
            'Корпус в 3D не проверялся. Физические испытания, проверка сигналов на проводах и точность измерений в эти результаты не входят.']
    write(dest/'Checks.txt','\n'.join(report)+'\n')
    print('\n'.join(report))
def archive(path,folder,base):
    files=[f for f in folder.rglob('*') if f.is_file() and f.suffix not in ['.kicad_prl','.lck','.bak'] and '-backups' not in str(f)]
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for f in sorted(files):z.write(f,f.relative_to(base))
    with zipfile.ZipFile(path) as z:assert z.testzip() is None and len(z.namelist())==len(files)
    print(path.name,len(files))
if __name__=='__main__':
    check()
    archive(root.parent/'Compact_Gerber_16.zip',dest/'Gerber',dest/'Gerber')
    archive(root.parent/'Compact_16.zip',dest,dest.parent)

"""Независимая сверка цепей по таблицам жгутов редакции 14 и ведомость монтажа."""
from mono_project import *
import csv,zipfile
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f,delimiter=';'))[1:]
def table(name,lines):
    with (dest/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,delimiter=';',lineterminator='\n').writerows(lines)
def groups(tree):
    return {n.get('name'):frozenset(p.get('ref')+'.'+p.get('pin') for p in n) for n in tree.findall('nets/net')}
def check():
    out=ET.parse(dest/'Mono.xml')
    now=groups(out)
    net={pin:name for name,pins in now.items() for pin in pins}
    parts={c.get('ref'):c for c in out.findall('components/comp')}
    original=[s for i in range(1,5) for s in groups(xml(i)).values()]
    pairs=[(r[0],r[3]) for r in rows(src(4)/'Harness.csv')]+[(r[0],r[1]) for r in rows(src(3)/'Harness.csv')]
    assert len(pairs)==29
    # В каждой паре замыкаем контакты прежнего кабеля. Сравнение по множествам
    # выводов учитывает и замыкания посторонних узлов, и потерянные выводы.
    for a,b in pairs:
        left,= [g for g in original if a in g]
        right,=[g for g in original if b in g]
        if left!=right:
            original.remove(left)
            original.remove(right)
            original.append(left|right)
    assert len(original)==len(now) and set(original)==set(now.values()),set(original)^set(now.values())
    assert len({net[p] for p in ['J101.2','J301.2','J102.2','J103.2','J304.2']})==5
    probe=[['Площадка','Порт на схеме','Цепь','Связь']]
    for a,b in pairs:
        if a.startswith('J308.'):a,b=b,a
        assert a.split('.')[0] in ports and b.split('.')[0] in tests
        probe.append([b,a,net[b],'На плате'])
    table('Probes',probe)
    smd={r['Ref'] for r in csv.DictReader(read(dest/'SMD.csv').splitlines())}
    bom=[['Позиция','Тип или номинал','Количество','Монтаж','Сторона','Посадочное место KiCad','Примечание']]
    for i in range(1,5):
        for row in rows(src(i)/'BOM.csv'):
            ref,val,q,kind,fp=row[:5]
            if ref in tests or ref in ports:continue
            assert fp==parts[ref].findtext('footprint'),ref
            side='B' if ref.startswith('DS') else 'F'
            note=row[5] if i!=4 else kind
            bom.append([ref,val,q,'SMD' if ref in smd else 'Модуль' if ref.startswith(('DS','M1')) else 'THT',side,fp,note])
    assert {r[0] for r in bom[1:]}==parts.keys()-ports-tests.keys()
    table('BOM',bom)
    harness=[['Контакт на плате','Цепь','Внешний контакт','Назначение','Разъём']]
    for i in [1,2]:
        for tag,_,to,title,kind in rows(src(i)/'Harness.csv'):
            if tag.split('.')[0] not in tests:harness.append([tag,net[tag],to,title,kind])
    for tag,_,to,key,plug,x,y,title in rows(src(4)/'Panel.csv'):
        harness.append([tag,net[tag],to,key+' / '+title,plug])
    table('Harness',harness)
    drc=json.loads(read(dest/'DRC.json'))
    assert not any(drc[k] for k in ['violations','unconnected_items','schematic_parity'])
    assert 'Errors 0  Warnings 0' in read(dest/'erc.rpt')
    gerber=dest/'Gerber'
    assert len(list(gerber.glob('*.gbr')))==9 and len(list(gerber.glob('*.drl')))==2
    for p in gerber.glob('*.gbr'):assert read(p).strip().endswith('M02*')
    for p in gerber.glob('*.drl'):assert read(p).strip().endswith('M30')
    # Размер по осям контура. Ширина линии 0,05 мм входит в габарит .gbrjob.
    profile=read(gerber/'Mono-Edge_Cuts.gbr')
    pts=[(int(x)/1e6,int(y)/1e6) for x,y in re.findall(r'X(\d+)Y(\d+)D0[12]\*',profile)]
    corners=[(0,0),(412,0),(412,204),(0,204)]
    assert {frozenset(pts[i:i+2]) for i in range(0,len(pts),2)}=={frozenset((corners[i-1],corners[i])) for i in range(4)}
    holes=read(gerber/'Mono-NPTH.drl')
    assert 'T3C3.200' in holes
    drill={(float(x),float(y)) for x,y in re.findall(r'X([\d.]+)Y([\d.]+)',holes.split('\nT3\n')[1])}
    assert drill=={(float(r[1]),204-float(r[2])) for r in rows(dest/'Mounting.csv')}
    assert len(drill)==10
    from math import hypot
    from collections import Counter
    lengths=Counter()
    for block in read(dest/'Mono.kicad_pcb').split('\n\t(segment\n')[1:]:
        data=block.split('\n\t)')[0]
        start,end=re.findall(r'\((?:start|end) ([\d.]+) ([\d.]+)\)',data)
        x,y=map(float,start)
        a,b=map(float,end)
        lengths[re.search(r'\(net "([^"]+)"\)',data)[1]]+=hypot(x-a,y-b)
    assert lengths['SCK']>400 and lengths['MOSI']>400
    assert all(f'DS{n} ' in read(dest/'Fit.txt') for n in range(1,5))
    report=[f'KiCad {drc["kicad_version"]}. ERC и DRC без ошибок и предупреждений, нет неподключённых контактов и расхождений платы со схемой.',
            f'Сверены {len(net)} выводов. Групп выводов с учётом одиночных NC — {len(now)}. Расхождений с четырьмя исходными XML после учёта {len(pairs)} жил по таблицам PCB3 и PCB4 нет.',
            'P0, DGND, E1_N, E2_N и V2_N на плате раздельны. Внешние переключатели и питание в это сравнение не входят.',
            f'Позиций в BOM — {len(bom)-1}, из них {len(smd)} SMD. Отдельно 10 групп контрольных площадок. Внешних подключений по Harness.csv — {len(harness)-1}.',
            'В комплекте 9 файлов Gerber, PTH и NPTH. Контур по осям 412 × 204 мм. Все 10 отверстий Ø3,2 в Excellon совпадают с Mounting.csv.',
            f'Сумма длин дорожек по слоям с учётом отводов, без вертикальных участков и выводов модулей. SCK {lengths["SCK"]:.1f} мм, MOSI {lengths["MOSI"]:.1f} мм.',
            'Физическую работу схемы, помехи и точность измерений эти проверки не подтверждают.']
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
    archive(root.parent/'Mono_Gerber_15.zip',dest/'Gerber',dest/'Gerber')
    archive(root.parent/'Mono_15.zip',dest,dest.parent)

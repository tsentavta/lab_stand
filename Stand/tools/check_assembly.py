"""Проверка общей схемы по независимым XML трёх блоков и исходной таблице жгутов."""
from pathlib import Path
from collections import defaultdict, Counter
from itertools import product
import csv
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Assembly'
CLI=Path(os.environ.get('KICAD_BIN',r'C:\Program Files\KiCad\10.0\bin'))/'kicad-cli.exe'
PAGES=['/','/Питание/','/Коммутация/','/Измерители STM32/','/Индикация/']
ORIGINAL={'Power':'Power/Power.xml','Switching':'Switching/Switching.xml','Readout':'Hardware/Readout.xml'}

def export():
    for args in [['erc','--exit-code-violations','-o','erc.rpt'],
                 ['export','netlist','--format','kicadxml','-o','Assembly.xml'],
                 ['export','pdf','--no-background-color','--exclude-pdf-property-popups','-o','Assembly.pdf']]:
        subprocess.run([CLI,'sch',*args,'Assembly.kicad_sch'],cwd=OUT,check=True)

def table(file,head,rows):
    with (OUT/file).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(head.split('|'))
        writer.writerows(rows)

def csvrows(f):
    with f.open(encoding='utf-8-sig') as file:return list(csv.reader(file,delimiter=';'))[1:]

class Links:
    def __init__(self):self.parents={}
    def root(self,t):
        self.parents.setdefault(t,t)
        if self.parents[t]!=t:self.parents[t]=self.root(self.parents[t])
        return self.parents[t]
    def join(self,*pins):
        if not pins:return
        key=self.root(pins[0])
        for p in pins[1:]:self.parents[self.root(p)]=key
    def groups(self):
        data=defaultdict(set)
        for t in self.parents:data[self.root(t)].add(t)
        return {frozenset(s) for s in data.values()}

def source_ref(block,r):
    m=re.fullmatch(r'([A-Z]+)(\d+)',r)
    offset={'Power':{'J':100},'Readout':{'J':300,'R':300,'F':300,'PS':300}}.get(block,{}).get(m[1],0)
    return m[1]+str(int(m[2])+offset)

def netlist(name):
    tree=ET.parse(name)
    comps=tree.findall('components/comp')
    refs={c.get('ref'):c for c in comps}
    assert len(comps)==len(refs),name
    return tree,refs

def props(c):
    return {f.get('name'):f.get('value') for f in c.findall('property')}

def signature(comp):
    source=comp.find('libsource')
    return comp.findtext('value'),source.get('lib'),source.get('part')

def pin(p):return tuple(p.split('.',1))

def inventory(doc,refs):
    project=json.loads((OUT/'Assembly.kicad_pro').read_text('utf8'))
    sheets=doc.findall('design/sheet')
    assert [s.get('name') for s in sheets]==PAGES
    assert [s.get('number') for s in sheets]==list('12345')
    assert [s.get('tstamps').strip('/') for s in sheets[1:]]==[s[0] for s in project['sheets'][1:]]
    entries=[]
    for r,c in refs.items():
        page=PAGES.index(c.find('sheetpath').get('names'))
        entries.append((page+1,r))
    assert Counter(n for n,r in entries)=={1:1,2:73,3:32,4:87,5:9}
    def order(row):
        m=re.fullmatch(r'([A-Z]+)(\d+)',row[1])
        return row[0],m[1],int(m[2])
    return sorted(entries,key=order)

def validate():
    doc,refs=netlist(OUT/'Assembly.xml')
    entries=inventory(doc,refs)
    reference=Links()
    before={}
    for block,filename in ORIGINAL.items():
        src,old=netlist(ROOT/filename)
        for oldref,c in old.items():
            r=source_ref(block,oldref)
            assert r not in before and r in refs,(oldref,r)
            expected=signature(c)
            if r=='J104':
                # В старой схеме S2.3 обозначает всю группу. В монтажной
                # таблице 3 и C3 уже обозначают физически разные лепестки.
                assert expected==('S2.3','Power','Range')
                expected=('S2.C3','Power','Range')
            assert signature(refs[r])==expected,r
            assert props(refs[r])['В исходной схеме']==oldref,r
            assert ('exclude_from_bom' in props(refs[r]))==('exclude_from_bom' in props(c)),r
            before[r]=[block,oldref]
        # Имена могут меняться между листами. Сравниваем множества конечных
        # выводов, включая неподключённые одиночные выводы.
        for n in src.findall('nets/net'):
            reference.join(*[(source_ref(block,c.get('ref')),c.get('pin')) for c in n.findall('node')])
    assert len(before)==199 and set(refs)-set(before)=={'J10','J308','J401'}
    assert len(reference.parents)==572
    wires=[]
    def cable(name,one,two,net):
        reference.join(pin(one),pin(two))
        wires.append([name,one,two,net])
    for dest in ['J101','J301']:
        for i,s in enumerate(['5V_IN','DGND'],1):
            cable('Ввод 5 В','J10.'+str(i),dest+'.'+str(i),s)
    orig=csvrows(ROOT/'Switching'/'Harness.csv')
    assert len(orig)==19
    for start,label,block,end,_ in orig:
        part,pad=pin(end)
        cable('Панель',start,source_ref(block,part)+'.'+pad,label)
    # Независимая спецификация жгута индикации. Первые два контакта — питание.
    bus=['3V3','DGND','SCK','MOSI','DC','RST','CS_V1','CS_V2','CS_A1','CS_A2']
    cn=['6.4','6.6','5.6','5.4','9.5','9.3','5.3','5.2','5.1','9.8']
    for i,(signal,pad) in enumerate(zip(bus,cn),1):
        cable('Индикация',f'J308.{i}',f'J401.{i}',signal)
        reference.join(('M1',pad),('J308',str(i)))
    actual=Links()
    nodes={}
    for n in doc.findall('nets/net'):
        contacts=[]
        for e in n.findall('node'):
            contact=e.get('ref'),e.get('pin')
            assert contact not in nodes,contact
            nodes[contact]=n.get('name')
            contacts.append(contact)
        actual.join(*contacts)
    assert len(nodes)==594 and set(nodes)==set(reference.parents)
    assert actual.groups()==reference.groups(),('Расхождение цепей',list(actual.groups()^reference.groups())[:4])
    assert len(actual.groups())==132
    nc={n for n in nodes.values() if 'unconnected-' in n}
    assert len(nc)==34
    assert all(len({nodes[pin(t)] for t in pair[1:3]})==1 for pair in wires)
    net=lambda r,t:nodes[(r,str(t))]
    assert len({net('J401',k) for k in range(1,11)})==10
    for i in range(1,5):
        seq=[1,2,4,3,6+i,5,6]
        assert [net('DS'+str(i),k) for k in range(1,8)]==[net('J401',p) for p in seq]
        assert [net('C'+str(i+2),k) for k in (1,2)]==[net('J401',1),net('J401',2)]
    assert len({net('J10',2),net('J102',1),net('J102',2),net('J103',1),net('J103',2)})==5
    assert net('J104',2)==net('J103',2)==net('J307',1)
    assert net('J104',1)!=net('J104',2)
    modes=check_controls(nodes)
    table('Harness.csv','Назначение|Откуда|Куда|Сигнал|Цепь KiCad',
          [line+[nodes[pin(line[1])]] for line in wires])
    table('Modes.csv','Работа|S1|E2 макс., В|NEG|FET|LAB5|V2+|V2−|X1|X3',modes)
    parts=[]
    connections=defaultdict(list)
    for (r,k),n in nodes.items():connections[n].append(f'{r}[{k}]')
    for num,r in entries:
        c=refs[r]
        fields=props(c)
        v,lib,item=signature(c)
        qty=int('exclude_from_bom' not in fields)
        info=fields.get('Описание','')
        parts.append([num,r,v,qty,lib+':'+item,*before.get(r,['','']),info])
    table('Parts.csv','Лист|Обозначение|Номинал или тип|В перечне, шт.|Символ|Исходный проект|Старое обозначение|Описание',parts)
    table('Nets.csv','Цепь KiCad|Выводов|Полный состав цепи',
          [[n,len(group),', '.join(sorted(group))] for n,group in sorted(connections.items())])
    report=[
        'Общая схема стенда, редакция 08. Проверка экспортированного XML.',
        'Листов 5. По порядку листов количество элементов — 1, 73, 32, 87 и 9.',
        f'Уникальных обозначений — {len(refs)}. Выводов — {len(nodes)}. Рабочих цепей — {len(connections)-len(nc)}, одиночных NC — {len(nc)}.',
        'Состав каждой цепи совпал с объединением трёх исходных XML, таблицы жгутов и новых контактных пар.',
        'У 199 исходных элементов сверены символы, номиналы и признак включения в перечень. Уточнена маркировка J104 с S2.3 на S2.C3.',
        'Новые элементы — ввод J10 и пара J308, J401. Всего 33 соединения жгутов, из них 19 с панели.',
        'Проверены все 28 выводов DS1–DS4, индивидуальные CS, общие линии SPI и питание.',
        'Проверены шесть положений работы и полярности. У контроллера нет прямой связи с измеряемыми цепями.',
        'В работах 1 и 5 выходы E1 и E2 разделены. В работе 2 выбранный полюс E1 связан с E2_N на X3.',
        'Проверка топологии не подтверждает электрическую прочность, устойчивость питания, действие прошивки и качество монтажа.']
    (OUT/'validation.txt').write_text('\n'.join(report)+'\n','utf8')
    print('\n'.join(report))

def check_controls(nodes):
    # Перед замыканием контактов восстанавливаем цепи из XML целого стенда.
    # Не объединяем произвольно выводы разъёмов, шунтов или разные полюса галет.
    def net(r,p=1):return nodes[(r,str(p))]
    rows=[]
    for mode,sign in product([1,2,5],[-1,1]):
        graph=Links()
        for r in ['S1','S2','S3','S4']:
            pos=({-1:1,1:2}[sign] if r=='S1' else {1:1,2:2,5:3}[mode])
            for i in [1,2,3]:
                graph.join(net(r,'C'+str(i)),net(r,4*(i-1)+pos))
        def same(a,b):return graph.root(a)==graph.root(b)
        g=net('J10',2)
        logic=[int(not same(g,net('M1',p))) for p in ['8.1','8.2','8.3']]
        assert logic==[int(sign>0),int(mode!=2),int(mode!=5)]
        assert same(net('J104'),net('J104',2))==(mode!=2)
        assert not same(net('J102'),net('J102',2)) and not same(net('J103'),net('J103',2))
        assert same(net('J303'),net('J102')) and same(net('J303',2),net('J102',2))
        assert same(net('J305',2),net('X2')) and same(net('J306'),net('X10'))
        assert same(net('J306',2),net('X15'))
        if mode==2:
            assert same(net('X1'),net('J102',2 if sign<0 else 1))
            assert same(net('X3'),net('J102',1 if sign<0 else 2))
            assert same(net('J103',2),net('X3'))
            assert same(net('J103',1),net('J305',1))
            assert same(net('J304',1),net('J305',1)) and same(net('J304',2),net('X3'))
            assert same(net('R5'),net('X15'))
            assert not same(net('J103'),net('X14')) and not same(net('J103',2),net('X20'))
            endpoints=['Вход A1','X3','E1_N' if sign<0 else 'E1_P','E1_P' if sign<0 else 'E1_N']
        else:
            assert same(net('J103'),net('X14')) and same(net('J103',2),net('X20'))
            assert same(net('J304'),net('X14')) and same(net('J304',2),net('X15'))
            assert same(net('R5'),net('J305'))
            assert same(net('R6'),net('X1')) and same(net('R6',2),net('X3'))
            assert not any(same(net('J102',k),net(x)) for k in (1,2) for x in ('X1','X3'))
            endpoints=['X14','X15','E1 отключён','E1 отключён']
        # Отдельная консервативная проверка гальванической связи.
        # Обычный компонент объединяет все свои выводы. У DC/DC и ISO1640
        # объединяем только выводы внутри каждой стороны барьера.
        bypart=defaultdict(list)
        for (r,k),n in nodes.items():
            if 'unconnected-' in n or re.fullmatch(r'(?:J|X)\d+|S[1-4]',r):continue
            zone=0
            if r.startswith('PS'):zone=int(int(k)>2)
            if r in ['U7','U8','U9']:zone=int(int(k)>4)
            bypart[r,zone].append(n)
        for group in bypart.values():graph.join(*group)
        assert not any(same(g,net(r,k)) for r in ('J102','J103','J303','J304','J305','J306') for k in (1,2))
        assert same(net('J102',2),net('J103',2))==(mode==2)
        rows.append([mode,sign,10 if mode==2 else 25,*logic,*endpoints])
    return rows

if __name__=='__main__':
    if not __debug__:raise SystemExit('Запустите без -O для проверки assert.')
    if '--export-assembly' in sys.argv:export()
    validate()


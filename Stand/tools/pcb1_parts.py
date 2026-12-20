"""Перечень для монтажа PCB1 и жгуты к штатным органам управления."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb1_project import *

xml=ET.parse(dest/'PCB1.xml')
parts={c.get('ref'):c for c in xml.findall('components/comp')}
nets={p.get('ref')+'.'+p.get('pin'):n.get('name') for n in xml.findall('nets/net') for p in n}
smd={r['Ref'] for r in csv.DictReader((dest/'SMD.csv').read_text(encoding='utf8').splitlines())}
def write(filename,rows):
    with (dest/filename).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,delimiter=';').writerows(rows)
jacks={'J101':'Phoenix Contact MSTBVA 2,5/2-G-5,08',
       'J102':'Phoenix Contact MKDS 1,5/2-5,08','J103':'Phoenix Contact MKDS 1,5/2-5,08',
       'J104':'JST B2B-XH-A','J105':'JST B3B-XH-A','J107':'JST B3B-XH-A',
       'J106':'JST B3P-VH','J108':'JST B3P-VH'}
bom=[['Позиция','Тип или номинал','Количество','Монтаж','Посадочное место KiCad','Примечание']]
for r,c in sorted(parts.items()):
    value=jacks.get(r,c.findtext('value'))
    desc=c.findtext("fields/field[@name='Описание']")
    if r in ('F1','F2'):value='Schurter 0031.8201 + T500mA 5×20 мм'
    if r in switches:desc='На плате только разъём. '+desc
    bom.append([r,value,1,'SMD' if r in smd else 'THT',c.findtext('footprint'),desc])
assert len(bom)==74
write('BOM.csv',bom)
h=[['PCB1','Цепь на PCB1','Внешний контакт','Функция','Соединитель на PCB1']]
harness=(root/'Assembly'/'Harness.csv').read_text(encoding='utf-8-sig').splitlines()
for _,peer,here,signal,_ in list(csv.reader(harness,delimiter=';'))[1:]:
    r=here.split('.')[0]
    if r in jacks:h.append([here,nets[here],peer,signal,jacks[r]])
assert len(h)==9
for r,name in switches.items():
    i='1' if name in ('RV102','SW101') else '2'
    if name.startswith('RV'):
        labels=['E'+i+'_N, начало','Движок','REF'+i+', конец']
    else:
        labels=['REG'+i+', работа','E'+i+'_P, общий','Разряд через R'+i+'12']
    for i,label in enumerate(labels,1):
        here=r+'.'+str(i)
        h.append([here,nets[here],name+'.'+str(i),label,jacks[r]])
assert len(h)==21 and {v[0] for v in h[1:]}=={p for p in nets if p.split('.')[0] in jacks}
write('Harness.csv',h)
print(len(bom)-1,'parts,',len(h)-1,'connections')

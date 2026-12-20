"""Монтажный перечень, жгуты и переход от нумерации Assembly к разъёмам ST morpho."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb2_project import *
xml=ET.parse(dest/'PCB2.xml')
parts={a.get('ref'):a for a in xml.findall('components/comp')}
nets={(n.get('ref'),n.get('pin')):a.get('name') for a in xml.findall('nets/net') for n in a}
signals={n.get('pin'):n.get('pinfunction') for n in xml.findall('nets/net/node') if n.get('ref')=='M1'}
smd={row['Ref'] for row in csv.DictReader(read(dest/'SMD.csv').splitlines())}
jacks={'J301':'Phoenix Contact MSTBVA 2,5/2-G-5,08','J302':'JST B4B-XH-A',
       'J303':'Phoenix Contact MKDS 1,5/2-5,08','J304':'Phoenix Contact MKDS 1,5/2-5,08',
       'J305':'JST B2B-XH-A','J306':'JST B2B-XH-A','J307':'Провод 0,5 мм² под пайку',
       'J308':'IDC 2×5, 2,54 мм, вертикальный с ключом'}
bom=[['Позиция','Тип или номинал','Количество','Монтаж','Посадочное место KiCad','Назначение и требования']]
for r,c in sorted(parts.items()):
    val=jacks.get(r,c.findtext('value'))
    note=c.findtext("fields/field[@name='Описание']")
    kind='SMD' if r in smd else 'THT'
    if r=='J307':kind='Пайка провода'
    if r=='M1':
        kind='Съёмный'
        note+=' Установить на двух гнёздах 2×19, шаг 2,54 мм, высота изолятора 8,5 мм.'
    if r.startswith('F'):val='Schurter 0031.8201 + T500mA 5×20 мм'
    if r.startswith('C'):note+=' Керамика X7R, ≥10 В. Проверить эффективную ёмкость под смещением.'
    if r in ['J305','J306']:note+='. Контакт 1 со стороны знака +, справа при взгляде сверху со стороны оператора.'
    if r in ['R327','R328','R329','R330']:note+=' Подбирать попарно с допуском 0,1 %.'
    bom.append([r,val,1,kind,fp(r),note])
assert len(bom)==88 and len(smd)==72
table(dest/'BOM.csv',bom)
h=[['Контакт PCB2','Цепь на PCB2','Контакт стенда','Сигнал в Assembly','Соединитель на PCB2']]
for _,left,right,signal,net in list(csv.reader(read(base/'Harness.csv').splitlines(),delimiter=';'))[1:]:
    for here,other in [(left,right),(right,left)]:
        r,i=here.split('.')
        if r not in jacks:continue
        assert other==peers[int(r[1:])-301]+'.'+i
        h.append([here,nets[r,i],other,signal,jacks[r]])
assert len(h)==26 and {r[0] for r in h[1:]}=={r+'.'+p for r,p in nets if r in jacks}
table(dest/'Harness.csv',h)
a=[['Контакт M1 на PCB2','Контакт M1 в Assembly','Вывод или питание','Цепь на PCB2','X, мм','Y, мм']]
reverse={num:old for old,num in mapping.items()}
for name in full:
    cn,i=map(int,name.split('.'))
    x=139.25+(60.96 if cn==10 else 0)+((i-1)%2)*2.54
    y=106-34.7-((i-1)//2)*2.54
    prev=reverse.get(name)
    assert nets['M1',name].startswith('unconnected-')==(not prev)
    a.append(['CN'+name,'CN'+prev if prev else '—',signals[name].split('_')[0] if prev else '—',nets['M1',name] if prev else 'NC',f'{x:.2f}'.replace('.',','),f'{y:.2f}'.replace('.',',')])
table(dest/'Morpho.csv',a)
print(len(a)-1,'pins',len(h)-1,'wires',len(bom)-1,'positions')


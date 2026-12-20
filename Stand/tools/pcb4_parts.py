"""Жгуты, перечень для монтажа и монтажные центры по файлам KiCad."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb4_project import *
from panel_layout import byref
import pcbnew as k
from collections import Counter
b=k.LoadBoard(str(dest/'PCB4.kicad_pcb'))
org=b.GetDesignSettings().GetAuxOrigin()
refs={f.GetReference():f for f in b.GetFootprints()}
def coords(p):
    a=p.GetPosition()
    return (a.x-org.x)/1e6,(org.y-a.y)/1e6
def ru(v):return f'{v:g}'.replace('.',',')
bom=[['Позиция','Тип','Количество','Назначение','Посадочное место']]
hs=[['Вывод PCB4','Цепь PCB4','Куда','Вывод','Назначение','На PCB4','На другом конце']]
ps=[['Вывод PCB4','Цепь PCB4','Вывод панели','Узел','Разъём на проводе','X на лице, мм','Y на лице, мм','Назначение']]
loc=[['Поз.','X контакта 1, мм','Y контакта 1, мм','X последнего, мм','Y последнего, мм','Выводов','Группа']]
housings=Counter()
other=Counter()
for r,ls in ports.items():
    f=refs[r]
    assert f.GetFPIDAsString()==fp(r)
    pads=sorted(f.Pads(),key=lambda p:int(p.GetNumber()))
    assert len(pads)==len(ls)
    n=len(ls)
    name=f'JST B{n}B-XH-A'
    if r=='J9':name='Пайка провода 0,5 мм²'
    if r.startswith('R'):name=('10' if r=='R5' else '100')+' кОм, 1 %, 0,25 Вт, DIN0207'
    bom.append([r,name,1,desc[r],fp(r)])
    loc.append([r,*map(ru,coords(pads[0])),*map(ru,coords(pads[-1])),n,desc[r]])
    if r.startswith('R'):continue
    mate='XHP-'+str(n) if n>1 else 'Пайка'
    if n>1:housings[n]+=1
    for i,(src,to) in enumerate(ls,1):
        p=pads[i-1]
        assert p.GetNumber()==str(i) and p.GetNetname()=='/'+wiring[src]
        ident=f'{r}.{i}'
        if r in panel:
            sel=src.split('.')[0]
            component='S2-S4' if sel in ('S2','S3','S4') else sel
            item=byref[component]
            name={'S1':'S1, знак','S2':'S2, галета A','S3':'S3, галета B','S4':'S4, галета C'}.get(sel,'Гнездо 4 мм')
            ps.append([ident,wiring[src],to,name,mate,ru(item.x),ru(item.y),desc[r]])
        else:
            assert ident==src
            target='PCB1' if to[1]=='1' else 'PCB2'
            if r in ['J1','J2','J5','J6']:peer='MKDS, зажим'
            else:
                peer=mate
                if i==1 and n>1:other[n]+=1
            hs.append([ident,wiring[src],target,to,desc[r],mate,peer])
assert len(bom)==23 and len(ps)==55 and len(hs)==20
table(dest/'BOM.csv',bom)
table(dest/'Harness.csv',hs)
table(dest/'Panel.csv',ps)
table(dest/'Locations.csv',loc)
hw=[['Позиция','Штук','Где установить']]
for n,c in sorted(housings.items()):hw.append([f'JST XHP-{n}',c,'На стороне PCB4'])
for n,c in sorted(other.items()):hw.append([f'JST XHP-{n}',c,'На стороне PCB1 и PCB2'])
num=sum(k*v for k,v in (housings+other).items())
assert num==82
hw+=[['JST SXH-001T-P0.6',num,'72 на PCB4 и 10 на стороне PCB1 и PCB2, без запаса'],
     ['Стойка изолирующая Ø6 × 8 мм с проходом M3',6,'Между дном и платой'],
     ['Винт M3 и гайка',6,'Головка со стороны PCB4 до Ø6 × 2,5 мм, длину выбрать по пакету'],
     ['Grayhill 71A30-01-3-02N',1,'S1, на панели'],
     ['Grayhill 71A30-03-3-03N',1,'S2–S4, три галеты на общем валу'],
     ['Изолированное гнездо 4 мм',14,'X1–X3, X10–X20 на панели']]
table(dest/'Hardware.csv',hw)
mount=[list(csv.reader(read(root/'PCB2'/'Mounting.csv').splitlines(),delimiter=';'))[0]]+rows(root/'PCB2'/'Mounting.csv')
for i,(u,v) in enumerate(posts,1):
    assert coords(refs['H'+str(i)])==(u,H-v)
    mount.append(['PCB4','H'+str(i),u,H-v,X+u,Y+H-v,'3,2',8])
table(dest/'Mounting.csv',mount)
# Вид сверху, то же начало координат, что и у общего STEP.
navy='#193b55'
teal='#006b6b'
gold='#a84c25'
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="460mm" height="300mm" viewBox="0 0 460 300"><rect x=".1" y=".1" width="459.8" height="299.8" fill="white" stroke="#193b55" stroke-width=".2"/>']
def text(x,y,s,sz=3.5,c=navy,align='middle'):
    svg.append(f'<text x="{x}" y="{y}" font-family="Arial" text-anchor="{align}" font-size="{sz}" fill="{c}">{s}</text>')
def line(x,y,u,v,c=navy,w=.22):
    svg.append(f'<path d="M{x} {y} L{u} {v}" fill="none" stroke="{c}" stroke-width="{w}"/>')
def outline(x,y,w,h,c=teal):
    svg.append(f'<rect x="{x}" y="{300-y-h}" width="{w}" height="{h}" stroke="{c}" fill="none" stroke-width=".25" stroke-dasharray="2,1"/>')
text(15,14,'ДНО  /  14     Крепление плат',5.4,navy,'start')
text(15,22,'Вид изнутри. Размеры в мм. Печать 100 % без подгонки.',3.2,navy,'start')
text(230,14,'ЗАДНЯЯ СТЕНКА',3.6)
text(437,14,'М 1:1',4.5)
line(320,18,420,18)
for x in [320,420]:line(x,15,x,21)
text(370,14,'Контроль 100 мм',3)
for name,x,y,w,h,title in [('PCB1',29,146,160,108,'Питание'),('PCB2',217,132,218,106,'Измерители и STM32'),('PCB4',X,Y,W,H,'Коммутация')]:
    c=gold if name=='PCB4' else teal
    outline(x,y,w,h,c)
    text(x+w/2,300-y-h/2-4,name+'   /   '+title,5,c)
    text(x+w/2,300-y-h/2+5,f'{w} × {h} мм',3.2,c)
for name,r,u,v,x,y,*_ in mount[1:]:
    x,y=int(x),300-int(y)
    c=gold if name=='PCB4' else teal
    svg.append(f'<circle cx="{x}" cy="{y}" r="1.6" stroke="{c}" stroke-width=".2" fill="none"/>')
    line(x-3.4,y,x+3.4,y,c)
    line(x,y-3.4,x,y+3.4,c)
    text(x-7 if int(u)>150 else x+7,y+1,r,2.9,c)
text(15,206,'Добавить 6 отверстий Ø3,2',4.3,gold,'start')
text(15,215,'под стойки PCB4 высотой 8 мм.',3.5,navy,'start')
text(15,229,'10 отверстий PCB1 и PCB2',3.5,teal,'start')
text(15,236,'сохранены из редакции 12.',3.5,teal,'start')
text(344,211,'Начало координат',4,navy,'start')
text(344,219,'в левом переднем углу.',3.5,navy,'start')
text(344,231,'X вправо, Y к задней стенке.',3.5,navy,'start')
text(230,294,'ПЕРЕДНЯЯ СТЕНКА    /    ОПЕРАТОР',3.6)
text(9,293,'0, 0',3.2)
svg.append('</svg>')
write(dest/'Template.svg','\n'.join(svg))
print('OK',len(hw)-1,'items',num,'contacts')

"""Материалы для монтажа PCB3. Шаблон накладывают на тыльную сторону панели."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb3_project import *
from panel_layout import W as face_width
xml=ET.parse(dest/'PCB3.xml')
parts={e.get('ref'):e for e in xml.findall('components/comp')}
nets={p.get('ref')+'.'+p.get('pin'):net.get('name') for net in xml.findall('nets/net') for p in net}
bom=[['Позиция','Тип','Количество','Сторона','Посадочное место','Примечание']]
for r,e in sorted(parts.items()):
    if r.startswith('C'):
        kind='1 мкФ X7R, ≥10 В, 1206'
        how='Рядом с '+('DS'+str(int(r[1])-2))
    elif r.startswith('DS'):
        kind='Waveshare 0.96inch OLED Module (D), SSD1315'
        how=channels[int(r[2])-1]+'. 128×64, белый. Гнёзда и крепёж учтены в Hardware.csv.'
    else:
        kind='IDC 2×5, шаг 2,54 мм, вертикальный с ключом'
        how='Прямой шлейф с J308. Совместить обозначения контакта 1.'
    bom.append([r,kind,1,'F' if r.startswith('DS') else 'B',fp(r),how])
table(dest/'BOM.csv',bom)
table(dest/'Hardware.csv',[
    ['Узел','Материал','Количество','Размеры и назначение'],
    ['DS1–DS4','Гнездо однорядное 1×7',4,'Шаг 2,54 мм, изолятор 8,5 мм. Сверить со штатными штырями.'],
    ['DS1–DS4','Изолирующая стойка M2',8,'Высота 11 мм, диаметр 4,2 мм. По 2 у нижнего края.'],
    ['DS1–DS4','Винт M2 с низкой головкой',16,'По одному с каждой стороны резьбовой стойки. Головка со стороны OLED до Ø3,8 × 1,25 мм.'],
    ['Панель','Клеевая стойка с резьбой M3',10,'Высота 16 мм с пяткой Ø10 мм, слой клея 0,5 мм отдельно.'],
    ['Панель','Винт M3 с низкой головкой',10,'Крепление PCB3 сзади в стойки, головка до Ø5,7 × 2,2 мм.'],
    ['Панель','Прозрачный поликарбонат',4,'34 × 20 × 1 мм.'],
    ['Панель','Чёрная клеевая маска',4,'34 × 20 × 0,2 мм, окно 24 × 13,2 мм по центру.'],
    ['J401','Прямой шлейф IDC 2×5 с двумя гнёздами',1,'Проверить соответствие 1–1 и длину по месту с запасом для снятия панели.']])
h=[['Контакт PCB2','Контакт PCB3','Сигнал','Приёмники на PCB3']]
for row in list(csv.reader(read(root/'PCB2'/'Harness.csv').splitlines(),delimiter=';'))[1:]:
    if not row[0].startswith('J308.'):continue
    a,net,b,_,_=row
    assert nets[b]==net and a.split('.')[1]==b.split('.')[1]
    h.append([a,b,net.lstrip('/'),', '.join(sorted(p for p,v in nets.items() if v==net and p!=b))])
assert len(h)==11
table(dest/'Harness.csv',h)
def fmt(n):return f'{n:g}'.replace('.',',')
m=[['Обозначение','Назначение','X PCB3, мм','Y PCB3, мм','X панели спереди, мм','Y от задней кромки, мм','X панели сзади, мм']]
for i,(x,y) in enumerate(posts,1):
    m.append(['H'+str(i),'Ось стойки М3']+list(map(fmt,(x,H-y,X+x,Y+y,face_width-X-x))))
for i,(x,y) in enumerate(centers,1):
    for name,title,u,v in [('','Оптический центр',x,y),('L','Левая опора M2',x-11.2,y+yh),('R','Правая опора M2',x+11.2,y+yh)]:
        m.append(['DS'+str(i)+name,title]+list(map(fmt,(u,H-v,X+u,Y+v,face_width-X-u))))
table(dest/'Mounting.csv',m)
assert face_width==460
doc=['<svg xmlns="http://www.w3.org/2000/svg" width="460mm" height="71mm" viewBox="0 0 460 71">',
     '<title>PCB3 · стойки на тыльной стороне панели · масштаб 1:1</title>',
     '<rect width="460" height="71" fill="white"/>',
     '<g font-family="Arial,sans-serif" stroke="#16364a" fill="none" stroke-width=".18">']
def tag(x,y,s,size=2.5,anchor='middle',color='#16364a'):
    doc.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" stroke="none" fill="{color}">{s}</text>')
def path(d):doc.append(f'<path d="{d}"/>')
def circle(x,y,r):doc.append(f'<circle cx="{x}" cy="{y}" r="{r}"/>')
def cross(x,y,s):path(f'M{x-s} {y}h{2*s} M{x} {y-s}v{2*s}')
path('M.1 70.9V.1H459.9V70.9')
tag(15,7,'PCB3     /     13        КРЕПЛЕНИЕ СТОЕК     •     ВИД ИЗНУТРИ',3.5,'start')
tag(15,13,'Совместить верх листа с задней кромкой панели. Окна DS4…DS1 слева направо.',2.65,'start')
tag(15,18,'Центры H1–H10 предназначены для приклеивания стоек. Панель не сверлить.',2.65,'start','#a83c16')
tag(230,6,'ЗАДНЯЯ КРОМКА',2.5)
path('M282 12H382 M282 9V15 M382 9V15')
tag(332,9,'Контрольная длина 100 мм',2.65)
tag(332,18,'Печатать в масштабе 100 %',2.6)
tag(440,10,'М 1:1',3.6,'end')
for n in ['H1','H2','H3']:
    it=byref[n]
    circle(face_width-it.x,it.y,it.cut/2)
    cross(face_width-it.x,it.y,3)
doc.append(f'<rect x="{face_width-X-W}" y="{Y}" width="{W}" height="{H}" stroke="#507b8e" stroke-dasharray="2 1"/>')
for i,(u,v) in enumerate(posts,1):
    x,y=face_width-X-u,Y+v
    circle(x,y,5)
    cross(x,y,3)
    tag(x-7,y+.9,'H'+str(i),2.55,'end')
for i,(u,v) in enumerate(centers,1):
    x,y=face_width-X-u,Y+v
    doc.append(f'<rect x="{x-14}" y="{y-8}" width="28" height="16" rx="1.5" stroke="#15775c" stroke-width=".32"/>')
    doc.append(f'<rect x="{x-17}" y="{y-10}" width="34" height="20" stroke="#15775c" stroke-dasharray="1 .8"/>')
    cross(x,y,3)
    tag(x,y-12.5,f'DS{i}   /   '+channels[i-1],2.8)
    tag(x,y+14.5,'28 × 16',2.5)
tag(17,45,'ЛЕВО',2.6)
tag(17,50,'ИЗНУТРИ',2.5)
tag(445,45,'ПРАВО',2.6)
tag(445,50,'ИЗНУТРИ',2.5)
tag(230,69.5,'Нижняя граница шаблона — кромка поперечины     •     71 мм от заднего края',2.45)
doc.append('</g></svg>')
write(dest/'Template.svg','\n'.join(doc)+'\n')
print(len(bom)-1,'positions',len(h)-1,'contacts',len(m)-1,'locations')


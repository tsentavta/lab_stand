"""Выпуск разметки, шаблонов 1:1 и размерных листов для комплекта 10."""
from insert_dims import *
from make_panel import (Pen,navy,muted,ink,pale,teal,rust,line,paper,white,black,mint,yellow,
                        dimension,canvas,mm,panel as draw_panel)
from io import BytesIO
import pymupdf
import ezdxf
from ezdxf import zoom
from math import sqrt
import csv

shade={'A3':'#235275','A4':teal,'A5':'#8C401E'}
heads={'A3':'ДИОДЫ','A4':'ПОЛЕВЫЕ ТРАНЗИСТОРЫ','A5':'КР198НТ1А'}
article={'A3':'01','A4':'02','A5':'05'}

def draw_face(p,n,art=False):
    w=width[n]
    b,t,o,v=p.rect,p.text,p.dot,p.path
    col=shade[n]
    b(0,0,w,80,paper,r=4)
    b(0,0,w,15,navy,r=4)
    b(0,8,w,7,navy)
    b(0,14,w,1,col)
    t(10,9.6,n,6,white,'B','start')
    t(23,9,heads[n],3.5 if n!='A4' else 3.1,white,'B','start')
    t(w-11,9,'№ '+article[n],3.2,yellow,'B','end')
    for x,y in screws(n):
        if art:o(x,y,1.45,white)
        else:
            o(x+.1,y+.3,2.8,'#71828A')
            o(x,y,2.65,'#B4C3CB',navy,.18)
            o(x,y,1.25,'#455F6B')
            v([(x-.85,y+.85),(x+.85,y-.85)],black,.4)
    for ref,x,y,count in slides[n]:
        t(x,max(19.6,y-18),ref+'   /   '+('ОБРАЗЕЦ' if count==3 else 'Д814Д'),3.2,col,'B')
        words=('1','2','3') if count==3 else ('ПР','ОБР')
        for i,s in enumerate(words):
            tx=x+(2*i-(count-1))*(4.7 if count==3 else 8.4)
            t(tx,y-11.1,s,3.4,ink,'B')
            v([(tx,y-9.8),(x+2*i-(count-1),y-5.7),(x+2*i-(count-1),y-4.2)],col,.38)
        sw=9 if count==3 else 7
        b(x-sw/2,y-2.5,sw,5,white if art else black,r=.65)
        if not art:
            dx=x-count+1
            b(dx-3.5,y-3.05,7.2,7.3,'#96A9B3',r=.85)
            b(dx-3.5,y-3.5,7,7,navy,r=.85)
            for xx in (-2.2,-1.25,1.25,2.2):
                v([(dx+xx,y-2.3),(dx+xx,y+2.3)],'#617980',.45)
            v([(dx,y-3.3),(dx,y+2.8)],yellow,.87)
    if n=='A3':
        v([(38,18),(38,47)],line,.3)
        for i,lab in enumerate(('Д223','Д9Б','Д814Д')):
            x=5+22*i
            b(x,49,21,10,'#DEE9EF',r=1)
            t(x+2,55.3,str(i+1),3.2,col,'B','start')
            t(x+6,55.3,lab,3.1,navy,'B','start')
        t(38,65,'SA2 действует только на Д814Д',3.05,ink,'B')
        t(38,75,'XP2   ↑   X10       /       XP1   ↓   X11',2.9,col,'B')
    if n=='A4':
        t(13,36,'X1   З',3.35,col,'B')
        t(78,27,'X2   С',3.35,col,'B')
        t(78,42,'X3   И',3.35,col,'B')
        for i,(lab,sgn) in enumerate((('КП303','−'),('КП305','±'),('2N7000','+'))):
            x=5+27.5*i
            b(x,49,26.5,15,'#DBEEE8',r=1)
            t(x+3,55,str(i+1),3.5,col,'B','start')
            t(x+8,55,lab,3.45,navy,'B','start')
            t(x+13.25,61.7,'S1    '+sgn,3.9,col,'B')
        t(46,75,'КП303    /    только минус на S1',3.2,rust,'B')
    if n=='A5':
        t(38,21,'ТОЛЬКО ПРЯМОЕ ВКЛЮЧЕНИЕ',3.2,rust,'B')
        t(38,27,'XP1   ↓   X11       /       XP3   ↑   X10',2.85,ink,'B')
        for i,(j,x,txt) in enumerate(jacks):
            b(x-5.3,30,10.6,13,'#F3E5D9',r=1)
            t(x,35,'5.'+str(i+1),3.15,navy,'B')
            t(x,41,txt,3.55,col,'B')
            v([(x,43),(x,44.8)],rust,.47)
        # Край наклейки вырезается вместе с открытым лотком.
        b(11,45,54,35,white if art else '#B6C5C8')
        if not art:
            b(11.7,46.4,52.6,31.3,'#DCE4E4',r=.55)
            for j,x,txt in jacks:
                b(x-1.5,45,3,.65,'#AD7129')
                v([(x,45.65),(x,47)],ink,.35)
            o(*exitpoint,2.05,navy)
            v([(15,60),(15,68),(15.8,71.5),(18,73.5),(22,74.5),(48,74.5),(54,73.5),(57,70),(58,65),(56,60),(52,57),(47,56.5),(38,58),(32,62),(30,67),(30,70)],'#D18928',1.45)
            b(12.75,45.5,4.5,16,'#90591B',r=.5)
            b(13.3,45.5,3.4,15,yellow,r=.4)
            for y in range(48,56,2):v([(13.3,y),(16.7,y)],rust,.26)
            t(25,54,'XP2',3.4,rust,'B')
    b(.16,.16,w-.32,79.68,None,navy,.27,3.9)

def emit(name,w,h,func,dpi=150,svg=False):
    stream=BytesIO()
    c=canvas.Canvas(stream,pagesize=(w*mm,h*mm),invariant=1)
    p=Pen(c)
    func(p)
    c.save()
    if svg:
        (OUT/(name+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}" stroke-linejoin="round">\n'+'\n'.join(p.svg)+'\n</svg>',encoding='utf8')
    else:
        with pymupdf.open(stream=stream.getvalue(),filetype='pdf') as doc:
            doc[0].get_pixmap(dpi=dpi).save(str(OUT/(name+'.png')))

def all_faces(p):
    p.rect(0,0,298,121,'#E1E9EB')
    for i,(n,x) in enumerate(zip(names,(10,103,212))):
        w=width[n]
        p.rect(x+1.6,13.4,w,80,'#BED0D2',r=4)
        p.rect(x,10.2,w,81,ink,r=4)
        p.rect(x,10,w,80,muted,r=4)
        draw_face(Pen(p.c,x,8),n)
        p.text(x+w/2,102,titles[n],4.5,navy,'B')
        p.text(x+w/2,111,f'{w} × 80 × '+('34,3' if n=='A5' else '36,5')+' мм',4,muted)
def fitted(p,n):
    draw_panel(p)
    x,y=origins[n]
    p.rect(x+1,y+2,width[n],80,ink,r=4)
    draw_face(Pen(p.c,x,y),n)
    if n!='A4':
        for ref in ['JP1','JP2','R1']:
            x,y,w,d,h,pins=panel.modules[ref]
            p.rect(x,y,w,d,navy if ref!='R1' else rust,r=2.2)
            for q in pins:p.dot(*panel.sockets[q][:2],3.8,muted,line,.25)
            if ref=='R1':p.text(x+w/2,y+8.2,'1к',3.7,white,'B')
    # Совмещение с панелью. Указатель селектора в положении данной работы.
    from make_panel import knob
    knob(p,275,255,13,{'A3':-30,'A4':0,'A5':30}[n],white)
    if n!='A4':
        for x,unit in [(50,'—'),(262,'—'),(368,'0,000')]:
            p.rect(x-14,38,28,16,'#02090D',r=1.5)
            p.text(x,46.5,unit,5.7,white,'M')
            p.text(x,50.55,'РАБОТА '+article[n][-1],2.13,white,'M')
    if n=='A4':
        p.rect(187,124,14,14,'#CAD3D9',muted,.23,1)
        p.dot(194,131,2.5,navy)
def outline(p,n,front=False,legend=True):
    w=width[n]
    p.rect(0,0,w,80,None,navy,.32,4)
    if front and n=='A5':
        p.rect(11,45,54,35,white,ink,.27)
        p.path([(11.1,80),(64.9,80)],white,.55)
        if legend:
            p.text(38,60,'Вырез 54 × 35',3,muted,'B')
            p.text(38,65,'Открыт вниз',2.7,muted)
    if not front:
        for x,y in screws(n):
            p.dot(x,y,5,None,line,.22)
        if legend:
            for code,x,y,s,d in carriers[n]:
                p.rect(x,y,s,d,'#E4EEED',teal,.2,.4,[1,1])
                p.text(x+s/2,y+d/2+.8,code,2.7,teal,'B')
    for tag,x,y,a,b in holes(n,front):
        if a==b:p.dot(x,y,a/2,None,ink,.31)
        else:p.rect(x-a/2,y-b/2,a,b,None,ink,.31,.65)
        p.path([(x-3.5,y),(x+3.5,y)],muted,.16)
        p.path([(x,y-3.5),(x,y+3.5)],muted,.16)
        if tag!='M2.5':
            p.text(x,y-(8 if front else 9 if tag=='K' else 5),tag,3.1,navy,'B')
            if not front and tag!='K':p.text(x,y+7.3,'X'+str(xp[n][tag]),2.8,ink)
    if not front and n!='A4':
        p.text(12,30,'Ключ',2.8,teal,'B')
    if front and n!='A5' and legend:
        for ref,x,y,count in slides[n]:
            p.rect(x-13.5,y-6,27,12,None,teal,.25,.2,[1.1,.85])
            for dx in (-11,11):p.dot(x+dx,y,2.3,None,teal,.28)
            p.text(x,y+12,'27 × 12',3,teal,'B')

def head(c,i,name,extra):
    c.setPageSize((297*mm,210*mm))
    c.bookmarkPage('m'+str(i))
    c.addOutlineEntry(name,'m'+str(i))
    p=Pen(c)
    p.text(12,13.6,name,6.25,navy,'B','start')
    p.text(285,13,'СТЕНД  10     /     '+extra+'     /     0'+str(i),3.65,teal,'B','end')
    p.path([(12,18),(285,18)],line,.25)
    return p
def foot(p,title):
    p.path([(12,193),(285,193)],line,.2)
    p.text(12,200,title,3.38,muted,'R','start')
def lines(p,x,y,seq,sz=3.65,d=6.05,col=ink):
    for i,txt in enumerate(seq):p.text(x,y+i*d,txt,sz,col,'R','start')
def hdr(p,x,y,txt):
    p.text(x,y,txt,4.1,teal,'B','start')
def table(p,x,y,widths,rows,h=7.5,sz=3.45):
    for i,row in enumerate(rows):
        pos=x
        p.rect(x,y+i*h,sum(widths),h,navy if i==0 else ('#EAF0F1' if i%2 else paper))
        for l,txt in zip(widths,row):
            p.text(pos+2,y+i*h+h*.68,txt,sz,white if not i else (teal if pos==x else ink),'B' if not i or pos==x else 'R','start')
            pos+=l
def scale(p,x,y):
    p.path([(x,y-2),(x,y),(x+100,y),(x+100,y-2)],teal,.28)
    p.text(x+50,y-1.2,'100 мм',3,teal,'B')
def intro(c):
    p=head(c,1,'Сменные измерительные вставки','ВИД СВЕРХУ   •   1 : 1')
    for i,(n,x) in enumerate(zip(names,[15,103,207])):
        draw_face(Pen(c,x,25),n)
        p.text(x+width[n]/2,114,'Работа '+article[n]+'    /    '+titles[n],3.9,shade[n],'B')
    table(p,12,121,[21,41,77,69,65],[
      ['Вставка','Габариты¹, мм','Соединения со стендом','Выбор образца','Внешние детали'],
      ['A3','76 × 80 × 36,5','XP1 → X11, XP2 → X10','SA1 и реверс Д814Д на SA2','JP1, R1 и JP2'],
      ['A4','92 × 80 × 36,5','XP1 → X1, XP2 → X2, XP3 → X3','SA1, знак на стенде задаёт S1','Только вставка A4'],
      ['A5','76 × 80 × 34,3','XP1 → X11, XP3 → X10','Штекер XP2 в одно из пяти гнёзд','JP1, R1 и JP2']],8,3.6)
    lines(p,12,162,['¹ Высота от лицевой панели до самой высокой жёсткой детали. Гибкий провод XP2 укладывается в лоток без натяжения.',
                      'Перед сменой вставки, образца или полярности обнулить E1 и E2, перевести оба тумблера в «Выкл». Снимать за боковые стенки.',
                      'Для работ 1 и 5 поставить JP1 между X13 и X14, R1 на 1 кОм между X16 и X17, JP2 между X19 и X20. Канал E1 выключен.'],3.7,7)
    p.text(12,186,'Работа 5. Обратный пробой КР198НТ1А на физическом стенде не исследовать.',4,rust,'B','start')
    foot(p,'Компоновка для опытного образца. Стр. 2 — посадка, стр. 3–5 — вставки, стр. 6 — монтаж, стр. 7 — шаблоны.')
def interface(c):
    p=head(c,2,'Посадка на панель и защита от разворота','СЕЧЕНИЕ   •   мм')
    t,b,v=p.text,p.rect,p.path
    hdr(p,12,28,'01   Штекер и гнездо, условный разрез   /   3 : 1')
    # Линейный размер в сечении идёт по нормали к панели.
    def z(h):return 137-3*h
    def slab(x,w,low,high,col,edge=ink):
        b(x,z(high),w,3*(high-low),col,edge,.24)
    slab(15,69,-1.5,0,'#9CB4BF')
    slab(39.5,30,0,5,navy)
    slab(45.5,18,-11,0,navy)
    slab(48.5,12,-11,5,white)
    slab(49,11,-9.5,8.5,'#E7AD4E')
    slab(44.1,20.8,8.5,11,'#B17C29')
    slab(15,69,11,13.5,'#CCD8DC')
    slab(48.5,12,11,20,'#E7AD4E')
    for x in (42.2,60.5):slab(x,6.3,14.1,17.3,'#BE9249')
    for x in (39.5,60.5):slab(x,9,13.5,14.1,'#EBC78F')
    slab(15,12,13.5,30.5,'#CCD8DC')
    slab(15,69,30.5,32.5,'#C7DFDC')
    slab(15,13,0,11,'#CCD8DC')
    v([(54.5,z(21)),(54.5,z(-12.5))],muted,.22,[1,1])
    for yy,txt in [(32.5,'Лицевая поверхность крышки'),(30.5,'Стык корпуса'),(20,'Конец резьбы M4'),
                   (13.5,'Дно толщиной 2,5'),(11,'Низ корпуса'),(8.5,'Буртик SA403'),(5,'Торец BIL 20'),
                   (0,'Панель стенда'),(-9.5,'Конец контакта')]:
        v([(84,z(yy)),(89,z(yy))],muted,.28)
        t(91,z(yy)+1.05,('%g'%yy).replace('.',','),3.28,teal,'B','start')
        t(103,z(yy)+1.05,txt,3.12,navy,'R','start')
    t(54.5,183,'Номинальный заход в гнездо 14,5',3.65,teal,'B')
    hdr(p,165,28,'02   Общий ключ A3 и A5   /   1 : 1')
    outline(Pen(c,185,42),'A3',False,False)
    b(190,55,14,14,None,rust,.32,1,[1,1])
    t(223,38,'К дисплеям',3.3,muted,'B')
    lines(p,165,131,['Ключ установить один раз на стенд в точке (194, 131).',
                         'От центра X10 отложить 26 влево и 1 вверх.',
                         'Подошва 14 × 14, слой клея 0,5, общая высота 29.',
                         'Штифт Ø5 входит в канал Ø6,8 с запасом 0,9 на сторону.',
                         'При развороте на 180° он упирается в сплошное дно.',
                         'Прямой ход оставляет 3,5 до касания штекеров.',
                         'Проверить защиту от перекоса без питания.',
                         'Для A4 ориентацию задаёт треугольник штекеров.'],3.47,6.65)
    foot(p,'Координаты X и Y отсчитывать от левого верхнего угла по наклонной панели. Нулевая отметка Z совпадает с лицом стенда.')
def detail(c,n):
    i=names.index(n)
    p=head(c,i+3,n+'    /    '+titles[n],'РАБОТА '+article[n]+'    •    1 : 1    •    мм')
    w=width[n]
    for bx,f in ((24,False),(134,True)):
        hdr(p,bx,28,'Основание, вид изнутри' if not f else 'Крышка, вид снаружи')
        outline(Pen(c,bx,41),n,f)
        dimension(p,bx,37,bx+w,37,str(w))
        dimension(p,bx-5,41,bx-5,121,'80')
    hdr(p,231,28,'Центры отверстий')
    entries=[['Узел','X','Y','Ø / паз']]+[[a,str(x),str(y),str(d).replace('.',',') if d==h else f'{d} × {h}'] for f in (False,True) for a,x,y,d,h in holes(n,f) if a!='M2.5']
    table(p,231,34,[14,11,11,18],entries,7.2,3.25)
    lines(p,231,88,['Четыре винта M2,5 × 10.','Отступ 5,5 по обеим осям.','Крышка 2, отверстия Ø2,9.',
                       'Основание под резьбу Ø2,05.','Стенки 2,5. Наружный R4.','Вход штекера Ø4,5.'],3.26,6.2)
    p.path([(12,128),(285,128)],line,.25)
    if n=='A3':
        table(p,12,136,[20,23,32,42],[
          ['SA1','SA2','Прибор','Направление'],
          ['1','Любое','Д223','Прямое'],['2','Любое','Д9Б','Прямое'],
          ['3','ПР','Д814Д','Прямое'],['3','ОБР','Д814Д','Обратное']],8.4)
        hdr(p,144,140,'Монтаж диодов')
        lines(p,144,149,['На левой плате 24 × 20 разместить VD1 и VD2, на правой — VD3.',
                          'Обе платы закрепить на опорах высотой 3,5. Аноды VD1 и VD2',
                          'подключить к SA1, катоды к XP2. К VD3 подходят две линии SA2.',
                          'Секция второго полюса SA1 остаётся свободной. Оба ползунка',
                          'перевести влево перед первичной проверкой.'],3.65,7)
    if n=='A4':
        table(p,12,136,[19,36,24,38],[
          ['SA1','Транзистор','Знак S1','Таблицы'],['1','КП303','−','2.1 и 2.2'],
          ['2','КП305','− или +','2.3 и 2.4'],['3','2N7000','+','2.5 и 2.6']],9.6)
        hdr(p,144,140,'Общий исток, раздельные затворы и стоки')
        lines(p,144,149,['На каждой плате 21 × 19 установить один VT и один резистор',
                          '10 МОм между затвором и истоком. Подложку КП305 соединить',
                          'с истоком, если она выведена отдельно. Истоки вернуть на XP3.',
                          'Цоколёвку сверить с паспортом конкретного корпуса. У КП303',
                          'блокировка положительного смещения есть только в модели.'],3.65,7)
    if n=='A5':
        table(p,12,133,[18,25,24,58],[
          ['Вход','Таблица','DA1','Включение'],['J1','5.1','7','База и эмиттер замкнуты'],
          ['J2','5.2','5','Коллектор свободен'],['J3','5.3','4','Эмиттер свободен'],
          ['J4','5.4','1 + 2','Эмиттер и коллектор вместе'],['J5','5.5','12','База и коллектор вместе']],8.65,3.26)
        hdr(p,144,139,'Горизонтальные гнёзда J1–J5 и провод XP2')
        lines(p,144,148,['Отверстия Ø2,45 в стенке лотка на Y = 45, высота Z = 27,5.',
                          'Слева направо X = 15 / 26,5 / 38 / 49,5 / 61. Сверлить вдоль −Y.',
                          'Провод от XP3 вывести через втулку Ø4 в точке (30, 70).',
                          'Для XP2 оставить свободную петлю около 85 мм и снять тягу',
                          'с пайки. В гнёздах J1–J5 использовать только один штекер Ø2.',
                          'Цифры на крышке соответствуют выводам матрицы DA1.'],3.58,6.55)
    foot(p,'Вид со стороны оператора. X вправо, Y вниз от левого верхнего угла вставки. Зелёным показаны монтажные платы и опоры.')
def switches(c):
    p=head(c,6,'Монтаж переключателей и коммутация','ПЛАТЫ    •    мм')
    for i,(typ,n) in enumerate([('OS203011MV9QN1',3),('OS202011MV4QN1',2)]):
        x=14+140*i
        hdr(p,x,29,typ+'    /    '+('SA1 на A3 и A4' if i==0 else 'SA2 на A3'))
        p.rect(x,39,108,48,paper,ink,.38)
        p.rect(x+25,49,58,28,None,muted,.25,1,[1.4,1])
        for u,v,d,tag in switch_drill(n):
            p.dot(x+54+4*u,63+v*4,2*d,white,teal,.33)
            if tag.isdigit():p.text(x+54+4*u,63+v*4+(6 if v>0 else -3.6),tag,3.4,ink,'B')
        dimension(p,x,36,x+108,36,'27')
        p.text(x+54,93,'4 : 1     /     Вид со стороны ползунка',3.35,muted,'B')
    lines(p,14,102,['Плата 27 × 12 × 1,6. Для выводов Ø0,8 с шагом 2 и междурядьем 2,5. Фиксаторы Ø1,8 при X = ±7, крепёж Ø2,3 при X = ±11.',
                    'Начало координат в центре платы. Перед монтажом проверить ориентацию по замыканиям. Размеры по чертежу C&K серии OS.'],3.55,6.2)
    table(p,12,116,[43,82,148],[
        ['Вставка и секция','Контакты физического переключателя','Подключение'],
        ['A3   /   SA1','1 и 5 общие, выбор 2 / 3 / 4','XP1 → 1 и 5. К 2, 3 подключить аноды VD1, VD2. От 4 идти к SA2.2. Выводы 6–10 свободны.'],
        ['A3   /   SA2','2 и 5 общие, 1–2 и 4–5 либо 2–3 и 5–6','2 от SA1.4, 5 к XP2. К аноду VD3 подключить 1 и 6, к катоду 3 и 4.'],
          ['A4   /   SA1, затвор','1 и 5 общие, выбор 2 / 3 / 4','XP1 → 1 и 5. Затворы VT1, VT2, VT3 подключить к контактам 2, 3, 4 соответственно.'],
        ['A4   /   SA1, сток','6 и 10 общие, выбор 7 / 8 / 9','XP2 → 6 и 10. Стоки VT1, VT2, VT3 на контакты 7, 8, 9. Истоки на XP3.'],
        ['A5   /   DA1','XP1 на общую шину, XP3 на провод XP2','Соединить с XP1 выводы 3, 6, 8, 9, 10 и 11. Объединить 1 и 2. Оставить 13 и 14 свободными.']],9,3.16)
    lines(p,12,180,['Контакты SA1 и SA2 в расчётных схемах упрощены. Для монтажа использовать физическую нумерацию выше и таблицу Wiring.csv.',
                    'Нижняя поверхность плат переключателей на Z = 20. Крепление каждой платы двумя винтами M2 × 6 с тыльной стороны крышки.'],3.6,6.35)
    foot(p,'До подачи питания проверить положения на разрыв и замыкание, отсутствие замыкания питания и соответствие указателей на крышках.')
def master(c):
    p=head(c,7,'Шаблоны для примерки','A4    •    1 : 1    •    мм')
    for n,x in zip(names,(15,103,207)):
        draw_face(Pen(c,x,22),n,True)
        outline(Pen(c,x,108),n,False,False)
        p.text(x+width[n]/2,151,n+'   /   ДНО',3.25,muted,'B')
    foot(p,'Печатать без подгонки. Сверху — крышки, снизу — основания изнутри. X направлен вправо.')
    scale(p,185,202)

def draw_pdf():
    pdf=OUT/'output'/'pdf'
    pdf.mkdir(parents=True,exist_ok=True)
    c=canvas.Canvas(str(pdf/'Inserts.pdf'),invariant=1)
    c.setTitle('Стенд 10 • Конструкция вставок A3, A4 и A5')
    c.setAuthor('РЭС')
    for func in (intro,interface,*[lambda c,n=n:detail(c,n) for n in names],switches,master):
        func(c)
        c.showPage()
    c.save()

def dxf():
    out=OUT/'DXF'
    out.mkdir(exist_ok=True)
    def write(key,w,h,r,geometry,notch=False):
        doc=ezdxf.new('R2010',units=4)
        model=doc.modelspace()
        for layer,c in [('OUTLINE',7),('DRILL',1),('SLOT',3)]:doc.layers.add(layer,color=c)
        def contour(x,y,w,h,r,layer,open_end=False):
            b=sqrt(2)-1
            pts=[(r,0,0),(w-r,0,b),(w,r,0),(w,h-r,b),(w-r,h,0),(r,h,b),(0,h-r,0),(0,r,b)] if r else [(0,0,0),(w,0,0),(w,h,0),(0,h,0)]
            if open_end:pts[1:1]=[(11,0,0),(11,35,0),(65,35,0),(65,0,0)]
            model.add_lwpolyline([(x+sx,y+sy,v) for sx,sy,v in pts],format='xyb',close=True,dxfattribs={'layer':layer})
        contour(0,0,w,h,r,'OUTLINE',notch)
        for tag,x,y,a,b in geometry:
            if a==b:model.add_circle((x,h-y),a/2,dxfattribs={'layer':'DRILL'})
            else:contour(x-a/2,h-y-b/2,a,b,.65,'SLOT')
        zoom.extents(model)
        doc.saveas(out/(key+'.dxf'))
    for n in names:
        for lid in (False,True):
            write(n+('_Lid' if lid else '_Base'),width[n],80,4,holes(n,lid),lid and n=='A5')
    for k in (2,3):
        write('SA'+str(4-k),27,12,0,[(s,x+13.5,y+6,d,d) for x,y,d,s in switch_drill(k)])
    # Истинный вид обращённой к оператору стенки лотка, ось Z вверх.
    write('A5_Jacks',57,9,0,[(j,x-9.5,3,2.45,2.45) for j,x,label in jacks])
    # Приспособление для фиксации центров при затяжке штекеров.
    for n in ('A3','A4'):
        write('Jig_'+('A3_A5' if n=='A3' else 'A4'),width[n],80,4,
              [(tag,x,y,4.1,4.1) for tag,num,x,y in plugs[n]])
    with (OUT/'Mounting.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream,delimiter=';')
        def row(entries):
            writer.writerow([str(e).replace('.',',') if isinstance(e,float) else e for e in entries])
        row(['Вставка','Узел','Элемент','X, мм','Y, мм','Z, мм','Размер, мм','Гнездо стенда','X панели','Y панели'])
        for n in names:
            x0,y0=origins[n]
            for side in (False,True):
                for tag,x,y,w,d in holes(n,side):
                    point=xp[n].get(tag)
                    row([n,'Крышка' if side else 'Дно',tag,x,y,'32,5' if side else 11,
                         ('Ø'+str(w) if w==d else f'{w} × {d}').replace('.',','),
                         'X'+str(point) if point else '',x+x0,y+y0])
            for tag,x,y,w,d in carriers[n]:
                row([n,'Плата, левый верх',tag,x,y,17,f'{w} × {d} × 1,6','','',''])
        for j,x,label in jacks:
            row(['A5','Стенка лотка',j,str(x).replace('.',','),45,'27,5','Ø2,45','','',''])
        row(['A5','Полка лотка','Ввод провода',*exitpoint,'23,5','Ø4','','',''])

if __name__=='__main__':
    for n in names:
        emit(n+'_Print',width[n],80,lambda p:draw_face(p,n,True),svg=True)
        emit('OnPanel_'+n,460,305,lambda p:fitted(p,n),90)
    emit('Front',298,121,all_faces,145)
    draw_pdf()
    dxf()

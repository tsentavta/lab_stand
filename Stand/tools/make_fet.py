"""Генератор схемы вставки A4. Повторный запуск заменяет ручные правки листа."""
import draw
from draw import *

draw.counter=12000
draw.doc=uid()
out=root/'FET'
out.mkdir(exist_ok=True)
sym('Lead','XP',circ(-1,0,1),[('PLUG',3,0,180,3)])
sym('Bias','R',path((-1.6,-4),(1.6,-4),(1.6,4),(-1.6,4),(-1.6,-4)),
    [('1',0,-7,270,3),('2',0,7,90,3)])
contacts=[]
g=''
for name,y in [('G',-16),('D',16)]:
    contacts.append((name,-11,y,0,4.3))
    g+=circ(-6,y,.7)+path((-5.3,y),(5.3,y-9))
    for j in range(3):
        dy=y+(j-1)*9
        g+=circ(6,dy,.7)+st(6,dy-2.6,str(1+j),1.45)
        contacts.append((name+str(j+1),11,dy,180,4.3))
for y in range(-20,12,2):g+=path((0,y),(0,y+1))
sym('Select','SA',g,contacts)
for kind in ['JFET','Depletion','Enhancement']:
    g=circ(0,0,6)+path((2,-5), (2,-3),(-1,-3))+path((2,5),(2,3),(-1,3))
    if kind=='JFET':
        g+=path((-1,-4),(-1,4))+path((-6,2),(-1,2))+path((-3,1),(-1,2),(-3,3))
    else:
        g+=path((-6,3),(-2.2,3),(-2.2,-3))
        if kind=='Enhancement':
            for y in [-3,0,3]:g+=path((-1,y-1),(-1,y+1))
        else:g+=path((-1,-4),(-1,4))
        g+=path((-1,0),(2,0),(2,3))+path((.6,-.85),(-1,0),(.6,.85))+circ(2,3,.25)
    sym(kind,'VT',g,[('D',2,-10,270,5),('G',-10,2 if kind=='JFET' else 3,0,4),('S',2,10,90,5)])

text(14,15,'Полевые транзисторы',3.65,navy,True)
text(14,21,'Лабораторная работа 2     /     Вставка A4     /     Общий исток',1.9)
text(218,15,'ЭЛЕКТРОНИКА    /    04',2.15,blue,True,'right')
text(218,21,'К стенду через X1, X2 и X3',1.8,muted,False,'right')
line(14,26,219,26,navy,.4)
place('Select','SA1',47,69,'2P3T',42,32,'X PICK_FET',42,36)
for j,(y,n,t) in enumerate([(53,'G','X1   /   Затвор'),(85,'D','X2   /   Сток'),(107,'S','X3   /   Исток')],1):
    place('Lead','XP'+str(j),17,y,t,17,y-5)
    text(14,y+6,t,1.7,blue)
    wire((20,y),(36 if j<3 else 92,y))
    label(26,y,n)
for j,(kind,model,part,caption) in enumerate([
    ('JFET','J303','КП303','p–n-переход'),
    ('Depletion','M305','КП305','Встроенный канал'),
    ('Enhancement','M7000','2N7000','Индуцированный канал')],1):
    for y,n in [(53,'G'),(85,'D')]:
        y+=(j-2)*9
        wire((58,y),(65,y))
        label(65,y,n+str(j))
    x=110+44*(j-1)
    y=67 if j==1 else 68
    text(x-17,34,f'{j:02}    /    {part}',2.1,navy,True)
    text(x-17,39,caption,1.68,blue)
    place(kind,f'VT{j}',x,65,part,x+9,63,'X '+model,x+9,67,'left')
    wire((x+2,55),(x+2,49))
    label(x+2,49,'D'+str(j))
    wire((x-25,y),(x-18,y),(x-10,y))
    label(x-25,y,'G'+str(j))
    dot(x-18,y)
    place('Bias','R'+str(j),x-18,86,'10 МОм',x-14,84,'R 10Meg',x-14,88,'left')
    wire((x-18,y),(x-18,79))
    wire((x-18,93),(x-18,107),(x+2,107))
    wire((x+2,75),(x+2,107))
    dot(x-18,107)
    if j<3:
        wire((x+2,107),(x+26,107))
        dot(x+2,107)
text(79,112,'Общий исток   /   Подложки VT2 и VT3 соединены со своими истоками.',1.76,blue)
line(14,117,219,117,navy,.35)
text(15,123,'SA1   /   Синхронный выбор затвора и стока',1.9,navy,True)
text(15,129,'Переключать при E1 = E2 = 0 В. Показано положение 1.',1.7)
text(15,135,'КП303     S1 минус. Не открывать переход затвора.',1.7)
text(15,141,'КП305     S1 минус или плюс. Для 2N7000 выбрать плюс.',1.7)
text(15,147,'R1–R3 разряжают затворы отключённых транзисторов.',1.7)
text(15,153,'Модель DC    /    lab = 2      fet = 1, 2 или 3      E2 до 10 В      I до 10 мА',1.74,blue)
header=f'''(kicad_sch (version 20250114) (generator "stand") (uuid "{draw.doc}") (paper "A4")
(title_block (title "Полевые транзисторы   /   A4") (rev "04") (company "Электроника")
(comment 1 "Выбор образца SA1") (comment 2 "Лабораторная работа 2"))
'''
symbols='\n'.join(v.replace('(symbol "'+k+'"','(symbol "FET:'+k+'"',1) for k,v in lib.items())
sch=header+'(lib_symbols\n'+symbols+')\n'+'\n'.join(sheet)+'\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n'
def physical(s):
    return s.replace('(in_bom no)','(in_bom yes)').replace('(on_board no)','(on_board yes)')
(out/'FET.kicad_sch').write_text(physical(sch.replace('lib_id "Stand:', 'lib_id "FET:').replace('project "Stand"','project "FET"')),'utf8')
(out/'FET.kicad_sym').write_text(physical('(kicad_symbol_lib (version 20241209) (generator "stand")\n'+'\n'.join(lib.values())+')\n'),'utf8')
(out/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "FET")(type "KiCad")(uri "$'+'{KIPRJMOD}/FET.kicad_sym")(options "")(descr "")))\n')
(out/'FET.kicad_pro').write_text(json.dumps({'meta':{'filename':'FET.kicad_pro','version':1},'sheets':[[draw.doc,'FET']]},indent=2)+'\n','utf8')


"""Генератор схемы A5. Повторный запуск заменит ручные правки листа."""
import draw
from draw import *

draw.counter=16000
draw.doc=uid()
out=root/'BJT'
out.mkdir(exist_ok=True)
sym('Lead','XP',circ(-1,0,1),[('PLUG',3,0,180,3)])
# Порядок контактов в символе и в XDA1 совпадает с нумерацией корпуса.
# Номера VT1–VT4 относятся к рис. 5.2 практикума.
order=[(131,'C3'),(121,'E3'),(126,'B3'),(92,'C2'),(82,'E2'),(87,'B2'),(55,'C1'),
       (40,'E1'),(50,'B1'),(171,'C4'),(161,'B4'),(156,'E45'),(188,'B5'),(198,'C5')]
g=path((-80,-14),(91,-14),(91,14),(-80,14),(-80,-14))
contacts=[]
for j,(x,pin) in enumerate(order,1):
    top=j in (3,6,8,9,10,11,13,14)
    contacts.append((pin,x-114,-18 if top else 18,270 if top else 90,4))
    g+=st(x-111,-11 if top else 11,str(j),1.6)
for j,x in enumerate((50,87,126,161,188),1):
    x-=114
    g+=circ(x,0,6)+path((x,-14),(x,-2))+path((x-4,-2),(x+4,-2))
    g+=path((x-2,-2),(x-5,3))+path((x-4.9,1),(x-5,3),(x-3.2,2))
    g+=path((x+2,-2),(x+5,3))
    g+=st(x-9 if j>=4 else x+10.5,0,'VT'+str(j),1.57)
    if j==1:g+=path((x-5,3),(x-10,3),(x-10,-14))
    elif j==5:g+=path((x-5,3),(x-5,8),(42,8))+circ(42,8,.35)
    else:g+=path((x-5,3),(x-5,14))
    if j in (4,5):g+=path((x+5,3),(x+10,3),(x+10,-14))
    else:g+=path((x+5,3),(x+5,14))
sym('KR198NT1A','DA',g,contacts)
# MP заканчивается одним свободным штекером XP2, а не пятью перемычками.
g=circ(-58,0,.7)+path((-57.3,0),(-50,-10.3))
contacts=[('XP3',-65,0,0,6.3)]
nodes=[(55,'P7','7'),(82,'P5','5'),(92,'P4','4'),(126,'P1_2','1+2'),(156,'P12','12')]
for x,name,t in nodes:
    contacts.append((name,x-105,-15,270,3.3))
    g+=circ(x-105,-11,.7)+st(x-105,-7,t,1.65)
sym('Probe','XP',g,contacts)
text(14,15,'КР198НТ1А в диодном включении',3.4,navy,True)
text(14,21,'Лабораторная работа 5     /     Вставка A5     /     Пять схем включения',1.85)
text(218,15,'ЭЛЕКТРОНИКА    /    05',2.1,blue,True,'right')
text(218,21,'К стенду через X11 и X10',1.8,muted,False,'right')
line(14,26,219,26,navy,.4)
place('Lead','XP1',17,37,'Анод',17,32,'',17,43)
wire((20,37),(40,37),(50,37),(87,37),(126,37),(161,37),(171,37))
label(25,37,'BUS')
for x in [40,50,87,126,161,171]:
    wire((x,37),(x,47))
    if x!=171:dot(x,37)
place('KR198NT1A','DA1',114,65,'КР198НТ1А',101,43,'X KR198',116,43)
for x in [188,198]:
    put(f'(no_connect (at {xy(x,47)}) (uuid "{uid()}"))')
text(193,37,'13, 14 свободны',1.7,muted,False,'')
place('Lead','XP3',17,109,'Катод',17,104,'',17,115)
wire((20,109),(40,109))
label(24,109,'PROBE')
place('Probe','XP2',105,109,'МП',48,114,'X PATCH',41,114)
for x,name,t in nodes:
    if x==126:
        wire((121,83),(121,87),(126,87),(131,87),(131,83))
        wire((126,87),(126,94))
        dot(126,87)
    else:wire((x,83),(x,94))
    label(x,92,name)
text(64,110,'МП    /    Штекер XP2 соединяет XP3 с одним из пяти гнёзд.',1.78,blue)
text(176,90,'VT5 не используется.',1.65)
text(176,96,'Эмиттер общий с VT4.',1.65)
text(176,102,'Номера VT1–VT4',1.65)
text(176,108,'даны по рис. 5.2.',1.65)
line(14,118,219,118,navy,.36)
text(15,124,'Прямо     XP1 → X11,  XP3 → X10        /        Обратно     XP1 → X10,  XP3 → X11',1.8,navy,True)
text(15,130,'Таблица',1.8,blue)
text(15,136,'Вывод',1.8)
for i,(_,_,t) in enumerate(nodes):
    text(37+17*i,130,'5.'+str(i+1),1.8,blue,False,'')
    text(37+17*i,136,t,1.8,muted,False,'')
text(15,142,'Замкнуты 8–9, 1–2 и 10–11. Базы VT1–VT4 соединены с XP1.',1.7)
text(15,148,'Смена XP2 при E2 = 0 В. Обратная ветвь только в модели',1.65,orange,True)
text(15,153,'для таблиц 5.2, 5.4 и 5.5. Не повторять пробой на макете.',1.65,orange,True)
header=f'''(kicad_sch (version 20250114) (generator "stand") (uuid "{draw.doc}") (paper "A4")
(title_block (title "КР198НТ1А   /   Вставка A5") (rev "05") (company "Электроника")
(comment 1 "Показан выбор вывода 7") (comment 2 "Лабораторная работа 5"))
'''
symbols='\n'.join(v.replace('(symbol "'+k+'"','(symbol "BJT:'+k+'"',1) for k,v in lib.items())
sch=header+'(lib_symbols\n'+symbols+')\n'+'\n'.join(sheet)+'\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n'
def physical(s):
    return s.replace('(in_bom no)','(in_bom yes)').replace('(on_board no)','(on_board yes)')
(out/'BJT.kicad_sch').write_text(physical(sch.replace('lib_id "Stand:', 'lib_id "BJT:').replace('project "Stand"','project "BJT"')),'utf8')
(out/'BJT.kicad_sym').write_text(physical('(kicad_symbol_lib (version 20241209) (generator "stand")\n'+'\n'.join(lib.values())+')\n'),'utf8')
(out/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "BJT")(type "KiCad")(uri "$'+'{KIPRJMOD}/BJT.kicad_sym")(options "")(descr "")))\n')
(out/'BJT.kicad_pro').write_text(json.dumps({'meta':{'filename':'BJT.kicad_pro','version':1},'sheets':[[draw.doc,'BJT']]},indent=2)+'\n','utf8')


"""Электрическая схема блока питания стенда. Генератор заменяет лист и локальную библиотеку."""
import csv
import draw
from draw import *

out=root/'Power'
out.mkdir(exist_ok=True)
draw.counter=21000
doc=uid()
parts=[]
pin_nums={'TMR':[1,2,4,5,6]}
def tag(x,y,name,left=False):
    a=180 if left else 0
    j='right bottom' if left else 'left bottom'
    put(f'(label {q(name)} (at {xy(x,y)} {a}) {font(1.6,j)} (uuid "{uid()}"))')
def nc(x,y):
    put(f'(no_connect (at {xy(x,y)}) (uuid "{uid()}"))')
def part(name,ref,x,y,val,rx,ry,detail='',vx=None,vy=None,side='',sz=1.6):
    assert ref not in [r[0] for r in parts]
    parts.append((ref,val,detail))
    props=''
    for key,v,xx,yy in [('Reference',ref,rx,ry),('Value',val,vx if vx!=None else rx,vy if vy!=None else ry+3.4)]:
        props+=f'(property {q(key)} {q(v)} (at {xy(xx,yy)} 0) {font(sz,side)})'
    props+=prop('Описание',detail,x,y,True)
    pp=''.join(f'(pin "{j}" (uuid "{uid()}"))' for j in pin_nums.get(name,range(1,len(pins[name])+1)))
    put(f'(symbol (lib_id "Power:{name}") (at {xy(x,y)} 0) (unit 1) '
        f'(exclude_from_sim yes) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")\n'
        f'{props}\n{pp}\n(instances (project "Power" (path "/{doc}" (reference "{ref}") (unit 1)))))')
def hpair(span=6,edge=3):
    return [('1',-span,0,0,span-edge),('2',span,0,180,span-edge)]
def vpair(span=6,edge=3):
    return [('1',0,-span,270,span-edge),('2',0,span,90,span-edge)]
def frame(x,y):return path((-x,-y),(x,-y),(x,y),(-x,y),(-x,-y))
sym('R','R',frame(3.2,1.3),hpair(6,3.2))
sym('RVrt','R',frame(1.3,3.2),vpair(6,3.2))
sym('Fuse','F',frame(3.2,1.3)+path((-3.2,0),(3.2,0)),hpair(6,3.2))
sym('C','C',path((-2.5,-.7),(2.5,-.7))+path((-2.5,.7),(2.5,.7)),vpair(4,.7))
sym('CH','C',path((-.7,-2.5),(-.7,2.5))+path((.7,-2.5),(.7,2.5)),hpair(4,.7))
sym('Dh','D',path((2,-2.3),(-2,0),(2,2.3),(2,-2.3))+path((-2,-2.3),(-2,2.3))+path((-2,0),(2,0)),
    [('K',-5,0,0,3),('A',5,0,180,3)])
sym('Dv','D',path((-2.3,2),(0,-2),(2.3,2),(-2.3,2))+path((-2.3,-2),(2.3,-2))+path((0,-2),(0,2)),
    [('K',0,-5,270,3),('A',0,5,90,3)])
sym('Ref','U',path((-3,2),(0,-2),(3,2),(-3,2))+path((-3,-3),(-3,-2),(3,-2),(3,-1))+path((0,-2),(0,2))
    +st(-2,-4,'1')+st(-2,4,'2')+st(-5,-1,'3'),
    [('K',0,-7,270,5),('A',0,7,90,5),('NC',-8,0,0,2)])
sym('Trim','RV',frame(4,1.4)+path((0,5),(0,1.4))+path((-1,3.2),(0,1.4),(1,3.2))
    +st(-5,2.8,'1',1.25)+st(-1.6,5,'2',1.25)+st(5,2.8,'3',1.25),
    [('1',-7,0,0,3),('2',0,7,90,2),('3',7,0,180,3)])
sym('PanelPot','RV',frame(1.4,5)+path((5,0),(1.4,0))+path((3.2,-1),(1.4,0),(3.2,1))
    +st(2.6,-6,'3',1.35)+st(5.5,-2,'2',1.35)+st(2.6,6,'1',1.35),
    [('CCW',0,8,90,3),('W',7,0,180,2),('CW',0,-8,270,3)])
sym('Jumper','JP',circ(-2,0,.7)+circ(2,0,.7)+st(0,-2,'NO',1.25),hpair(5,2.7))
sym('Switch','SW',circ(-7,-6,.8)+circ(-7,6,.8)+circ(6,0,.8)+path((5.2,0),(-6.2,6))
    +st(-3.2,-6,'ON',1.4)+st(-3.2,8,'OFF',1.4)+st(-7,-8,'1',1.35)+st(6,2.5,'2',1.35)+st(-7,8,'3',1.35),
    [('RUN',-11,-6,0,3.2),('COM',10,0,180,3.2),('OFF',-11,6,0,3.2)])
def connector(name,dy,s):
    g=frame(5,dy+3)
    p=[]
    for i,yy in enumerate([-dy,dy],1):
        g+=circ(s*1,yy,1)+st(-s*2,yy,str(i))
        p.append((str(i),s*8,yy,180 if s==1 else 0,6))
    sym(name,'J',g,p)
connector('Input',10,1)
connector('Output',15,-1)
connector('Range',4,-1)
# Сток обращён к J1. Встроенный диод проводит от стока к истоку.
g=st(-10,-2.5,'D 3',1.42)+st(10,-2.5,'2 S',1.42)+st(3,8.5,'G 1',1.48)
g+=path((-5,4),(-5,0),(-5,-5),(-2,-5),(-2,-7),(2,-5),(-2,-3),(-2,-5))
g+=path((2,-7.4),(2,-2.6))+path((2,-5),(5,-5),(5,4))
g+=path((0,4),(0,0),(5,0))+path((-1.3,1.9),(0,0),(1.3,1.9))
for x in (-5,0,5):g+=path((x-1.6,4),(x+1.6,4))
g+=path((-6.6,5.5),(6.6,5.5))+circ(-5,0,.32)+circ(5,0,.32)
sym('PMOS','Q',g,[('G',0,10,90,4.5),('S',14,0,180,9),('D',-14,0,0,9)])
g=frame(19,15)+st(-12,-10,'2  IN+',1.55)+st(-12,10,'1  IN−',1.55)
g+=st(11,-10,'+15 В  4',1.55)+st(11,0,'COM  5',1.55)+st(11,10,'−15 В  6',1.55)
g+=path((-1,-14),(-1,14))+path((1,-14),(1,14))
sym('TMR','PS',g,[('VIN-',-23,10,0,4),('VIN+',-23,-10,0,4),('OUT+',23,-10,180,4),
                    ('COM',23,0,180,4),('OUT-',23,10,180,4)])
# У TMR 1 отсутствует контакт 3.
lib['TMR']=lib['TMR'].replace('(number "5"','(number "6"').replace('(number "4"','(number "5"').replace('(number "3"','(number "4"')
g=frame(12,12)+st(-7.3,0,'3 IN',1.55)+st(6,-8,'OUT 2',1.55)+st(6,8,'SET 1',1.55)+st(3,0,'TAB = 2',1.35)
sym('LT3092','U',g,[('SET',16,8,180,4),('OUT',16,-8,180,4),('IN',-16,0,0,4)])
g=path((-11,-12),(11,0),(-11,12),(-11,-12))+st(-7,-5,'−',2.2)+st(-7,5,'+',2.2)
g+=st(-12.4,-7,'2',1.45)+st(-12.4,3,'3',1.45)+st(11,-2,'6',1.45)
g+=st(-4,-10.7,'7',1.45)+st(-4,10.7,'4',1.45)
# Свободные контакты 1, 5 и 8 размещены на отдельной стороне символа.
for x,t in [(3,'1'),(7,'5'),(11,'8')]:g+=st(x,9,t,1.25)
sym('OPA','U',g,[('NC1',3,13,90,2),('IN-',-15,-5,0,4),('IN+',-15,5,0,4),
    ('V-',-2,14,90,6.91),('NC5',7,13,90,2),('OUT',15,0,180,4),('V+',-2,-14,270,6.91),('NC8',11,13,90,2)])
# Для ERC явно задаём направления выходов, сигнальных входов и цепей питания.
for name,kinds in [('TMR',['passive','passive','power_out','power_out','power_out']),
                   ('LT3092',['passive','output','power_in']),
                   ('OPA',['passive','input','input','power_in','passive','output','power_in','passive'])]:
    seq=iter(kinds)
    import re
    lib[name]=re.sub(r'\(pin passive line',lambda m:'(pin '+next(seq)+' line',lib[name])
def capacitor(code,x,y,val='100n',left=False,h=False):
    data={'100n':'100 нФ, X7R, 50 В','10u':'10 мкФ, X7R, 16 В','4u7':'4,7 мкФ, X7R, 50 В',
          '1u':'1 мкФ, X7R, 16 В','47p':'47 пФ, C0G, 50 В','1n':'1 нФ, C0G, 50 В'}
    if h:part('CH',code,x,y,val,x-2,y-2.8,data[val],x+5,y-2.8,sz=1.42)
    else:part('C',code,x,y,val,x+(-4 if left else 4),y-1.6,data[val],side='right' if left else 'left',sz=1.45)
def resistor(code,x,y,val,desc='',vertical=False,left=False):
    desc=desc or '0,1 %, 0,125 Вт, ≤ 25 ppm/°C'
    if vertical:
        part('RVrt',code,x,y,val,x+(-3 if left else 3),y-1.6,desc,side='right' if left else 'left',sz=1.44)
    else:part('R',code,x,y,val,x-4.3,y-3,desc,x+4.3,y-3,sz=1.45)
def diode(code,x,y,vertical=False):
    part('Dv' if vertical else 'Dh',code,x,y,'1N4148',x+4 if vertical else x,y-2 if vertical else y-4.7,
         'Vishay 1N4148, DO-35. Полоса на корпусе — катод (1).',x+4 if vertical else x,y+1.6 if vertical else y+5,side='left' if vertical else '',sz=1.45)
def link(*pts):
    wire(*pts)
    for p in pts[1:-1]:dot(*p)
def legend(x,y,t):
    text(x,y,t,1.63,muted)
text(14,15,'Два независимых канала питания',3.65,navy,True)
text(14,22,'Учебный стенд     /     Принципиальная электрическая схема     /     Питание от внешнего источника 5 В',1.92)
text(451,15,'ЭЛЕКТРОНИКА     /     06',2.15,blue,True,'right')
text(451,22,'E1   0…10 В      •      E2   0…10 / 25 В      •      до 10 мА',1.8,muted,False,'right')
panel(14,126,29,85,'01','Вход   /   5 В, не менее 1 А')
part('Input','J1',24,63,'5V IN',24,43,'Двухконтактный разъём с ключом, шаг 5,08 мм. 1 +5 В, 2 возврат.')
part('PMOS','Q1',64,53,'AO3401A',64,39,'P-MOS, SOT-23. Защита от переполюсовки входа.')
wire((32,53),(50,53))
tag(35,53,'VIN')
wire((78,53),(100,53))
tag(100,53,'P5')
link((32,73),(64,73),(100,73))
wire((64,63),(64,73))
tag(100,73,'P0')
legend(18,81,'P0 — возврат только первичной цепи. Q1 включён стоком к J1.')
for i,x in [(1,131),(2,294)]:
    panel(x,x+157,29,85,'0'+str(i+1),'Изолированное питание E'+str(i))
    part('Fuse','F'+str(i),x+27,52,'T500mA',x+27,43,'Плавкая вставка с задержкой, 500 мА, ≥ 32 В DC, с держателем.')
    wire((x+15,52),(x+21,52))
    tag(x+15,52,'P5',True)
    part('TMR','PS'+str(i),x+88,62,'TMR 1-0523',x+88,40,'TRACO Power, SIP-6, изолированный DC/DC, вход 4,5…9 В, выход ±15 В / ±33 мА.')
    link((x+33,52),(x+40,52),(x+53,52),(x+65,52))
    link((x+15,72),(x+40,72),(x+53,72),(x+65,72))
    tag(x+15,72,'P0',True)
    for j,(xx,val) in enumerate([(40,'10u'),(53,'100n')],1):
        capacitor(f'C{i}0{j}',x+xx,62,val,j==1)
        wire((x+xx,52),(x+xx,58))
        wire((x+xx,66),(x+xx,72))
    for yy,key in [(52,'H'),(72,'L')]:
        link((x+111,yy),(x+127,yy),(x+139,yy))
        tag(x+139,yy,key+str(i))
    for j,yy in [(3,57),(4,67)]:
        capacitor(f'C{i}0{j}',x+127,yy,'4u7')
        wire((x+127,yy-5),(x+127,yy-4))
        wire((x+127,yy+4),(x+127,yy+5))
    wire((x+111,62),(x+127,62))
    dot(x+127,62)
    legend(x+4,81,f'H{i} − L{i} ≈ 30 В. Средняя точка PS{i}.5 служит только для фильтра. К выходу её не подключать.')

def channel(i,top):
    def id(prefix,j):return f'{prefix}{i}{j:02d}'
    def c(j):return id('C',j)
    def r(j):return id('R',j)
    def u(j):return id('U',j)
    def y(a):return top+a
    def t(x,a,net,left=False):tag(x,y(a),net,left)
    def w(*pts):wire(*[(x,y(a)) for x,a in pts])
    def rail(*pts):link(*[(x,y(a)) for x,a in pts])
    def cap(j,x,a,val='100n',left=False,h=False):capacitor(c(j),x,y(a),val,left,h)
    def res(j,x,a,val,desc='',vertical=False,left=False):resistor(r(j),x,y(a),val,desc,vertical,left)
    hv,lo,ref,reg,fb=(s+str(i) for s in ('H','L','REF','REG','FB'))
    pos,neg=f'E{i}_P',f'E{i}_N'
    good='1 %, 0,125 Вт'
    panel(14,451,y(0),y(96),'0'+str(3+i),'E1   /   Смещение затвора   •   0…10 В' if i==1 else 'E2   /   Питание нагрузки   •   0…10 или 0…25 В')
    for x,head in [(110,'Ограничитель тока'),(232,'Регулировка напряжения'),(378,'Отключение выхода')]:
        text(x,y(5),head,1.93,blue,True)
    # Две последовательно включённые опоры. Нижняя даёт ОУ запас хода у 0 В.
    w((25,18),(43,18))
    t(25,18,hv,True)
    res(1,49,18,'15k','1 %, 0,25 Вт')
    w((55,18),(66,18),(66,21))
    rail((66,21),(85,21),(89,21))
    dot(66,y(21))
    t(89,21,ref)
    part('Ref',u(1),66,y(36),'LM4040A-2.5',54,y(34),'LM4040AIM3-2.5/NOPB, SOT-23. Опора 2,500 В.',side='right')
    part('Ref',u(2),66,y(68),'LM4040A-2.0',54,y(66),'LM4040AIM3-2.0/NOPB, SOT-23. Смещение возврата 2,048 В.',side='right')
    for a in [36,68]:nc(58,y(a))
    w((66,21),(66,29))
    w((66,43),(66,52),(66,61))
    dot(66,y(52))
    rail((66,52),(85,52),(90,52))
    t(90,52,neg)
    w((66,75),(66,83))
    rail((66,83),(85,83),(90,83))
    t(90,83,lo)
    for j,a,b,d in [(5,36,21,52),(6,68,52,83)]:
        cap(j,85,a)
        w((85,d),(85,a+4))
        w((85,b),(85,a-4))
    legend(18,y(91),f'{neg} выше {lo} на 2,048 В. Опора {ref} выше {neg} на 2,5 В.')
    # Цепи SET и OUT соединяются у внутреннего плюса канала.
    part('LT3092',u(3),137,y(33),'LT3092EST',137,y(14),'LT3092EST#PBF, SOT-223. Теплоотводящий фланец соединить с выводом 2.')
    rail((106,33),(113,33),(121,33))
    t(106,33,hv,True)
    cap(7,113,45,'100n',True)
    w((113,33),(113,41))
    w((113,49),(113,54))
    t(113,54,lo)
    w((153,25),(168,25))
    res(2,174,25,'24R9')
    rail((180,25),(207,25),(211,25))
    t(211,25,reg)
    rail((153,41),(158,41),(165,41))
    res(3,171,41,'22k1')
    w((177,41),(184,41))
    part('Trim',id('RV',1),191,y(41),'5k CAL',187,y(36),'Bourns 3296W-1-502LF, 5 кОм, подстройка тока. Движок соединён с 3.',196,y(36),sz=1.43)
    w((191,48),(202,48),(202,41))
    rail((198,41),(202,41),(207,41))
    dot(207,y(41))
    w((207,25),(207,41),(207,57),(196,57))
    w((158,41),(158,57),(165,57))
    res(4,171,57,'6k19')
    w((177,57),(186,57))
    part('Jumper',id('JP',1),191,y(57),'LOW',187,y(52),'Штыревой разъём 1×2 с перемычкой. Снята при настройке 10 мА, установлена для ≈ 2 мА.',196,y(52),sz=1.45)
    legend(111,y(65),f'{id("RV",1)} — подстройка тока. {id("JP",1)} замкнута для ≈ 2 мА.')
    if i==1:
        text(111,y(78),'E1_P и E1_N подключить к S1 и V1 до смены знака.',1.67,blue,True)
        legend(111,y(85),'S1 находится на стенде. Плюс и минус этого блока не меняются.')
        legend(111,y(91),'Положение «минус» для КП303 выбирают до включения выхода.')
    else:
        # Изолированная от контроллера дополнительная секция селектора S2.
        w((117,81),(132,81))
        t(117,81,fb,True)
        dot(132,y(81))
        for j,a in [(9,75),(10,87)]:
            w((132,81),(132,a),(143,a))
            res(j,149,a,'100k')
            w((155,a),(166,a),(166,81))
        dot(166,y(81))
        w((166,81),(181,81))
        part('Range','J4',189,y(85),'S2.3',189,y(70),'Два контакта изолированной секции переключателя. 1 от R209 и R210, 2 E2_N.')
        w((181,89),(176,89),(176,93))
        t(176,93,neg,True)
        text(197,y(78),'S2.3',1.64,blue,True)
        legend(197,y(84),'Открыт  10 В')
        legend(197,y(90),'Замкнут  25 В')
    # Параллельное регулирование. ОУ отводит избыток тока, диод блокирует подпитку нагрузки.
    part('PanelPot',id('RV',2),233,y(68),'10k LIN',228,y(65),'Bourns 3590S-2-103L, 10 оборотов, ручная установка напряжения.',side='right',sz=1.55)
    w((233,60),(233,54))
    t(233,54,ref,True)
    w((240,68),(245,68),(250,68))
    dot(245,y(68))
    res(5,245,79,'2M2',good,True)
    w((245,68),(245,73))
    w((245,85),(245,89))
    res(6,256,68,'4k7',good)
    w((262,68),(269,68),(269,55),(285,55))
    dot(269,y(68))
    cap(8,269,79,'1u')
    w((269,68),(269,75))
    w((269,83),(269,89))
    w((233,76),(233,89))
    rail((233,89),(245,89),(269,89))
    t(269,89,neg)
    part('OPA',u(4),300,y(50),'OPA197D',309,y(39),'OPA197ID, SOIC-8. 1, 5 и 8 свободны.',309,y(42.4),sz=1.45)
    for off in [3,7,11]:nc(300+off,y(63))
    w((298,36),(298,32))
    t(298,32,hv)
    w((298,64),(298,71))
    t(298,71,lo,True)
    rail((262,45),(274,45),(285,45))
    t(262,45,fb,True)
    w((262,45),(262,32),(262,18),(293,18))
    dot(262,y(32))
    w((262,32),(249,32))
    res(7,243,32,'100k')
    w((237,32),(231,32))
    t(231,32,neg,True)
    res(8,299,18,'300k')
    w((305,18),(362,18),(362,28),(362,50))
    t(362,18,reg)
    w((274,45),(274,26),(295,26))
    cap(9,299,26,'47p',h=True)
    w((303,26),(322,26),(322,50))
    rail((315,50),(322,50),(327,50))
    res(11,333,50,'33R',good)
    w((339,50),(345,50))
    diode(id('D',1),350,y(50))
    w((355,50),(362,50))
    cap(10,318,80)
    w((318,76),(318,71))
    t(318,71,hv)
    w((318,84),(318,90))
    t(318,90,lo)
    cap(11,362,69,'1n',True)
    w((362,50),(362,65))
    dot(362,y(50))
    w((362,73),(362,83))
    t(362,83,neg,True)
    legend(283,y(79),'Развязка ОУ')
    legend(283,y(85),'у выводов 7 и 4')
    # Выходной переключатель в положении OFF отключает регулятор и разряжает порт.
    part('Switch',id('SW',1),395,y(34),'ON / OFF',395,y(15),'SPDT, разрыв до замыкания, ≥ 36 В DC / 0,1 А. 2 общий, 1 работа, 3 разряд.')
    w((362,28),(384,28))
    dot(362,y(28))
    res(12,381,55,'100R','1 %, 0,25 Вт, импульсостойкий',True)
    w((384,40),(381,40),(381,49))
    w((381,61),(381,64))
    diode(id('D',2),413,y(49),True)
    w((413,44),(413,34))
    w((413,54),(413,64))
    part('Output',f'J{i+1}',440,y(49),f'E{i}',440,y(23),'Двухконтактный выходной разъём 5,08 мм. 1 плюс, 2 плавающий минус.')
    rail((405,34),(413,34),(432,34))
    t(417,34,pos)
    rail((381,64),(413,64),(432,64))
    t(417,64,neg)
    text(379,y(75),'Показано положение OFF.',1.73,blue,True)
    legend(379,y(81),'Контакт 1 — рабочий выход.')
    legend(379,y(87),'Контакт 3 — разряд через 100 Ом.')
    legend(379,y(93),'До смены режима выключить оба выхода.')
channel(1,89)
channel(2,190)
line(14,291,451,291,navy,.4)
text(15,298,'До подключения вставок снять LOW и настроить ток на нагрузке, начиная с минимума CAL. Без настройки ток может превысить 10 мА.',1.81,navy,True)
text(15,304,'Не объединять P0, L1, L2, E1_N и E2_N. Рабочие соединения выходов выполняются только переключателями и перемычками стенда.',1.78)
text(15,310,'J4 — отдельная секция переключателя режима. Изолировать от сигнального контакта FET измерителя и от DGND. В работе 2 контакт разомкнут.',1.78)
text(15,316,'Первый вариант схемы для макета. Ограничение тока относится к постоянному режиму. Проверить включение, сброс нагрузки, нагрев и устойчивость.',1.78,orange)
header=f'''(kicad_sch (version 20250114) (generator "stand") (uuid "{doc}") (paper "A2")
(title_block (title "Источники E1 и E2") (company "Электроника    /    Питание стенда") (rev "06")
 (comment 1 "Схема электрическая принципиальная") (comment 2 "Лабораторные работы 1, 2 и 5"))
'''
symbols='\n'.join(v.replace('(symbol "'+k+'"','(symbol "Power:'+k+'"',1) for k,v in lib.items())
def device(s):
    return s.replace('(in_bom no)','(in_bom yes)').replace('(on_board no)','(on_board yes)').replace('(exclude_from_sim no)','(exclude_from_sim yes)')
(out/'Power.kicad_sch').write_text(header+'(lib_symbols\n'+device(symbols)+')\n'+'\n'.join(sheet)+'\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n','utf8')
(out/'Power.kicad_sym').write_text(device('(kicad_symbol_lib (version 20241209) (generator "stand")\n'+'\n'.join(lib.values())+')\n'),'utf8')
(out/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Power")(type "KiCad")(uri "$'+'{KIPRJMOD}/Power.kicad_sym")(options "")(descr "")))\n')
(out/'Power.kicad_pro').write_text(json.dumps({'meta':{'filename':'Power.kicad_pro','version':1},'sheets':[[doc,'Power']]},indent=2)+'\n','utf8')
with (out/'Parts.csv').open('w',encoding='utf-8-sig',newline='') as fp:
    w=csv.writer(fp,delimiter=';')
    w.writerow(['Обозначение','Номинал или тип','Описание'])
    w.writerows(sorted(parts))
print(f'{len(parts)} элементов в {out}')


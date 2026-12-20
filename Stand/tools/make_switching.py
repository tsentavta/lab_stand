"""Панель коммутации. Генератор заменяет лист, локальную библиотеку и перечень."""
import csv
import re
import draw
from draw import *

out=root/'Switching'
out.mkdir(exist_ok=True)
draw.counter=27000
doc=uid()
parts=[]
pad={}
def symbol(name,prefix,graphic,contacts):
    pad[name]=[str(p[0]) for p in contacts]
    sym(name,prefix,graphic,contacts)
    numbers=iter(pad[name])
    # Для галет сохраняем маркировку изготовителя, включая неподвижные резервные контакты.
    lib[name]=re.sub(r'\(number "\d+"',lambda m:'(number "'+next(numbers)+'"',lib[name])
    lib[name]=lib[name].replace('(exclude_from_sim no)','(exclude_from_sim yes)').replace('(in_bom no)','(in_bom yes)').replace('(on_board no)','(on_board yes)')

def add(typ,ref,x,y,value,rx,ry,info,sz=1.98,show=False,bom=True):
    assert ref not in [r[0] for r in parts]
    parts.append((ref,value,1 if bom else 0,info))
    a=f'(property "Reference" {q(ref)} (at {xy(rx,ry)} 0) {font(sz)})'
    a+=f'(property "Value" {q(value)} (at {xy(rx,ry+4.4)} 0) {font(1.7,h=not show)})'
    a+=prop('Описание',info,x,y,True)
    p=''.join(f'(pin "{n}" (uuid "{uid()}"))' for n in pad[typ])
    put(f'(symbol (lib_id "Switching:{typ}") (at {xy(x,y)} 0) (unit 1) '
        f'(exclude_from_sim yes) (in_bom {"yes" if bom else "no"}) (on_board yes) (dnp no) (uuid "{uid()}")\n'
        f'{a}\n{p}\n(instances (project "Switching" (path "/{doc}" (reference "{ref}") (unit 1)))))')

def tag(x,y,s,left=False):
    a=180 if left else 0
    j='right bottom' if left else 'left bottom'
    put(f'(label {q(s)} (at {xy(x,y)} {a}) {font(1.77,j)} (uuid "{uid()}"))')
def nc(x,y):
    put(f'(no_connect (at {xy(x,y)}) (uuid "{uid()}"))')
def terminal(x,y,n,dx):
    if n is None:nc(x,y)
    else:
        wire((x,y),(x+dx,y))
        tag(x+dx,y,n,dx>0)

def rotary(count):
    g=''
    contacts=[]
    free=[]
    for j in range(3):
        y=j*22
        g+=circ(-9,y,.92)+st(-9,y-3.1,f'C{j+1}',1.65)
        contacts.append((f'C{j+1}',-16,y,0,6.08))
        levels=[-5,5] if count==2 else [-6,0,6]
        g+=path((-8.08,y),(8.08,y+levels[0]))
        for k,dy in enumerate(levels):
            num=4*j+k+1
            g+=circ(9,y+dy,.92)+st(5.2,y+dy-1.6,str(num),1.53)
            contacts.append((str(num),16,y+dy,180,6.08))
        free.extend(range(4*j+count+1,4*j+5))
    for yy in range(-1,43,3):g+=path((-2,yy),(-2,yy+1.4))
    for k,i in enumerate(free):
        xx=6+(k-(len(free)-1)/2)*8
        contacts.append((str(i),xx,64,90,3.3))
        g+=circ(xx,60,.7)+st(xx,57.5,str(i),1.4)
    symbol(f'Rotary{count}','S',g,contacts)
rotary(2)
rotary(3)
for size in [1,2,4]:
    h=(size-1)*3+3
    g=path((-5,-h),(5,-h),(5,h),(-5,h),(-5,-h))
    contacts=[]
    for i in range(size):
        y=i*6-(size-1)*3
        g+=circ(1,y,1)+st(-2,y,str(i+1),1.6)
        contacts.append((str(i+1),9,y,180,7))
    symbol('Jack'+str(size),'J',g,contacts)
symbol('Socket','X',circ(0,0,1.7)+circ(0,0,.92),[('1',0,7,90,5.3)])
symbol('Resistor','R',path((-4,-1.5),(4,-1.5),(4,1.5),(-4,1.5),(-4,-1.5)),
       [('1',-7,0,0,3),('2',7,0,180,3)])
symbol('Cord','JP',circ(-5,0,.8)+circ(5,0,.8)+path((-4.2,0),(-3,-2.5),(3,-2.5),(4.2,0)),
       [('1',-8,0,0,2.2),('2',8,0,180,2.2)])

text(14,15,'Коммутация источников и измерительных цепей',3.65,navy,True)
text(14,22,'Учебный стенд     /     Принципиальная электрическая схема     /     Показаны работа 1 и положение S1 «Минус»',1.96)
text(451,15,'ЭЛЕКТРОНИКА      /      07',2.4,blue,True,'right')
text(451,22,'Панель    •    Работы 1, 2 и 5',1.88,muted,False,'right')
panel(14,153,29,81,'01','От источников Power')
panel(160,454,29,81,'02','К измерителю Readout     /     STM32')
plugs=[
    (25,'E1','Power J2',['E1_P','E1_N']),
    (71,'E2','Power J3',['E2_P','E2_N']),
    (117,'S2.C3','Power J4',['RANGE','RNG_N']),
    (171,'Режим','Readout J2',['DGND','NEG','FET','LAB5']),
    (221,'V1','Readout J3',['E1_P','E1_N']),
    (269,'V2','Readout J4',['V2_P','V2_N']),
    (317,'A1','Readout J5',['F_P','DRAIN']),
    (365,'A2','Readout J6',['KAT','SENSE']),
    (413,'IGND','Readout J7',['E2_N'])]
for i,(x,name,dest,names) in enumerate(plugs,1):
    m=len(names)
    add('Jack'+str(m),'J'+str(i),x,57,name,x,41,
        f'{m} конт. • {dest}. '+', '.join(f'{k} {n}' for k,n in enumerate(names,1)))
    text(x+10,41,name,1.88,blue,True)
    for k,n in enumerate(names):terminal(x+9,57+6*k-3*(m-1),n,20)
    text(x-5,74,dest,1.88,navy,True)

panel(14,118,87,195,'03','S1   /   Полярность E1')
panel(125,454,87,195,'04','Один вал     /     S2, S3 и S4     /     Положения сверху вниз    1  •  2  •  5')
text(451,91.4,'71A30-03-3-03N     •     разрыв до замыкания',1.77,blue,True,'right')
sections=[
    (65,'S1','71A30-01-3-02N','Минус  /  Плюс',
     'Отдельный вал. 3 полюса, 2 положения. Выводы 3, 4, 7, 8, 11, 12 резерв.',
     [('G_SEL','E1_N','E1_P'),('S_SEL','E1_P','E1_N'),('DGND','NEG',None)]),
    (177,'S2','71A30-03-3-03N','Галета A   /   E2',
     'Один переключатель Grayhill с тремя галетами S2, S3, S4. 9 полюсов, 3 положения.',
     [('E2_P','D_P','F_P','D_P'),('E2_N','D_N','SOURCE','D_N'),('RANGE','RNG_N',None,'RNG_N')]),
    (289,'S3','71A30-03-3-03N','Галета B   /   V2',
     'Средняя галета S2–S4. Переключение V2 и привязка неактивного шунта через R5. Входит в S2.',
     [('V2_P','D_P','F_P','D_P'),('V2_N','SENSE','SOURCE','SENSE'),('PARK','F_P','SENSE','F_P')]),
    (401,'S4','71A30-03-3-03N','Галета C   /   E1 и код',
     'Задняя галета S2–S4. Подключение E1 и выбор номера работы. Входит в S2.',
     [('GATE','G_OFF','G_SEL','G_OFF'),('SOURCE',None,'S_SEL',None),('DGND',None,'FET','LAB5')])]
for i,(x,ref,model,desc,detail,rows) in enumerate(sections):
    m=2 if i==0 else 3
    name=f'Rotary{m}'
    y=116
    add(name,ref,x,y,model,x-34,101,detail,bom=i<2)
    text(x-23,101,desc,1.99,blue,True)
    for row,(common,*legs) in enumerate(rows):
        yy=y+row*22
        terminal(x-16,yy,common,-21)
        for v,dy in zip(legs,[-5,5] if m==2 else [-6,0,6]):
            terminal(x+16,yy+dy,v,21)
    for k,dx,dy,*_ in pins[name]:
        if dy==64:nc(x+dx,y+dy)
    text(x-37,y+60,'Резерв',1.69,muted)
    text(x,189,['71A30-01-3-02N','C3    •    J3 замкнут в работах 1 и 5','C3    •    Опора неактивного шунта','C3    •    DGND только для кода'][i],1.7,navy,True,'')
    if i>1:line(x-56,98,x-56,192,'165 184 197',.2)

panel(14,120,201,282,'05','Работа 2     /     Вставка A4')
panel(126,454,201,282,'06','Работы 1 и 5     /     Вставка A3 или A5')
def socket(k,x,y,n):
    add('Socket','X'+str(k),x,y,'4 mm',x,y-6,'Изолированное гнездо 4 мм. Цепь '+n+'.')
for i,(x,n,name) in enumerate([(33,'GATE','Затвор'),(66,'DRAIN','Сток'),(99,'SOURCE','Исток')],1):
    socket(i,x,223,n)
    wire((x,230),(x,235),(x+8,235))
    tag(x+8,235,n,True)
    text(x,212,name,1.71,muted,False,'')
for ref,y,v,description,u,w in [
    ('R5',249,'10k','10 кОм, 1 %, 0,25 Вт. К неактивному шунту через S3.3.','PARK','E2_N'),
    ('R6',269,'100k','100 кОм, 1 %, 0,125 Вт. Между X1 и X3 только в работах 1 и 5.','G_OFF','SOURCE')]:
    add('Resistor',ref,65,y,v,65,y-4.1,description)
    terminal(58,y,u,-24)
    terminal(72,y,w,24)
    text(65,y+4.4,v,1.79,blue,True,'')
text(130,214,'Съёмные элементы   /   JP1, JP2 и R1 устанавливают на гнёзда панели. Внутренних перемычек под ними нет.',1.94)
ports={14:(153,'D_P'),13:(189,'ANOD'),12:(206,'ANOD'),11:(223,'ANOD'),10:(263,'KAT'),
       15:(303,'SENSE'),16:(322,'SENSE'),17:(360,'R_RET'),18:(377,'R_RET'),19:(394,'R_RET'),20:(434,'D_N')}
for k,(x,n) in ports.items():
    socket(k,x,237,n)
    wire((x,244),(x,252))
for a,b in [(13,12),(12,11),(15,16),(17,18),(18,19)]:
    wire((ports[a][0],252),(ports[b][0],252))
for a,b,ref in [(14,13,'JP1'),(16,17,'R1'),(19,20,'JP2')]:
    ax,bx=ports[a][0],ports[b][0]
    cx=(ax+bx)//2
    if ref.startswith('JP'):
        add('Cord',ref,cx,252,'LINK',cx,245,f'Съёмная перемычка X{a}–X{b}. Два штекера 4 мм.')
        extent=8
    else:
        add('Resistor',ref,cx,252,'1k',cx,245,'Съёмный резистор 1 кОм, 0,1 %, 0,5 Вт между X16 и X17.')
        extent=7
    wire((ax,252),(cx-extent,252))
    wire((cx+extent,252),(bx,252))
for i in [13,12,16,17,18,19]:dot(ports[i][0],252)
for i in [14,11,10,15,18,20]:
    x,n=ports[i]
    wire((x,252),(x,261),(x+7,261))
    tag(x+7,261,n,True)
text(341,256.7,'1 кОм',1.72,blue,True,'')
for x,desc in [(243,'Вставка'),(283,'A2  /  J8')]:
    text(x,225,desc,1.95,blue,True,'')
    line(x-15,228,x+15,228,blue,.27)
text(132,270,'A3      XP1 → X11     XP2 → X10',1.93,navy,True)
text(243,270,'A5      XP1 → X11     XP3 → X10',1.93,navy,True)
text(351,270,'V2      X14 (+)     X15 (−)',1.93,navy,True)
text(132,277,'Направление тока A2     X10 → J8.1 → шунт → J8.2 → X15.    В режиме 2 ток A1 идёт от F_P через J7.1 и J7.2 к X2.',1.83)
line(14,288,454,288,navy,.42)
text(15,295,'Перед сменой работы, полярности или вставки обнулить E1 и E2 и перевести оба выхода в OFF.',2.06,navy,True)
text(300,295,'V2 ≈ 0 не означает, что E2 отключён.',1.89,orange,True)
text(15,302,'Выбор работы       1   •   25 В, FET и LAB5 открыты       2   •   10 В, FET замкнут       5   •   25 В, LAB5 замкнут',1.87)
text(15,309,'J3 подключать только к Power J4.   DGND относится к цифровым контактам J4.   J9 идёт к Readout J7 от E2_N до S2.',1.85)
text(15,316,'S1 «Минус» обязателен для КП303.  Для КР198НТ1А режим обратного пробоя оставлен только в модели.',1.87,orange,True)

header=f'''(kicad_sch (version 20250114) (generator "stand") (uuid "{doc}") (paper "A2")
(title_block (title "Коммутация стенда") (company "Электроника    /    Панель")
 (rev "07") (comment 1 "Схема электрическая принципиальная") (comment 2 "Лабораторные работы 1, 2 и 5"))
'''
symbols='\n'.join(v.replace('(symbol "'+k+'"','(symbol "Switching:'+k+'"',1) for k,v in lib.items())
(out/'Switching.kicad_sch').write_text(header+'(lib_symbols\n'+symbols+')\n'+'\n'.join(sheet)+'\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n','utf8')
(out/'Switching.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "stand")\n'+'\n'.join(lib.values())+')\n','utf8')
(out/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Switching")(type "KiCad")(uri "$'+'{KIPRJMOD}/Switching.kicad_sym")(options "")(descr "")))\n')
(out/'Switching.kicad_pro').write_text(json.dumps({'meta':{'filename':'Switching.kicad_pro','version':1},'sheets':[[doc,'Switching']]},indent=2)+'\n','utf8')
with (out/'Parts.csv').open('w',encoding='utf-8-sig',newline='') as fp:
    w=csv.writer(fp,delimiter=';')
    w.writerow(['Обозначение','Номинал или тип','Заказать, шт.','Описание'])
    w.writerows(parts)
print(f'{len(parts)} элементов в {out}')


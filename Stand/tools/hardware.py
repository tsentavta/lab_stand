"""Генератор схемы измерительной платы. Запускается отдельно от make.py."""
from draw import *
import draw
import csv
folder=root/'Hardware'
folder.mkdir(exist_ok=True)
draw.counter=5000
page=uid()
parts=[]
expected={}
refnums={}
def ref(prefix):
    refnums[prefix]=refnums.get(prefix,0)+1
    return prefix+str(refnums[prefix])
def nc(x,y):
    put(f'(no_connect (at {xy(x,y)}) (uuid "{uid()}"))')
def tag(x,y,n,left=False):
    a=180 if left else 0
    just='right bottom' if left else 'left bottom'
    put(f'(label {q(n)} (at {xy(x,y)} {a}) {font(1.48,just)} (uuid "{uid()}"))')
def define(name,prefix,graph,contacts):
    if name in lib:return
    pins[name]=contacts
    ps=''
    for num,namep,x,y,angle,length,kind in contacts:
        ps+=f'(pin {kind} line (at {xy(x,-y)} {angle}) (length {length*1.27:.4f}) (name {q(namep)} {font(1.15)}) (number {q(num)} {font(1.15)}))\n'
    lib[name]=(f'(symbol "{name}" (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) '
        '(exclude_from_sim yes) (in_bom yes) (on_board yes)\n'
        +prop("Reference",prefix,0,-7)+prop("Value",name,0,7,True)
        +f'\n(symbol "{name}_0_1" {graph})\n(symbol "{name}_1_1" {ps}))')
def add(name,design,x,y,value,net,rx,ry,vx,vy,sz=1.55,side=''):
    assert design not in expected
    expected[design]={row[0]:conn for row,conn in zip(pins[name],net)}
    assert len(expected[design])==len(pins[name])
    parts.append((design,value,name))
    ps=''
    for n,val,xx,yy in [('Reference',design,rx,ry),('Value',value,vx,vy)]:
        ps+=f'(property {q(n)} {q(val)} (at {xy(xx,yy)} 0) {font(sz,side)})'
    pp=''.join(f'(pin "{r[0]}" (uuid "{uid()}"))' for r in pins[name])
    put(f'(symbol (lib_id "Readout:{name}") (at {xy(x,y)} 0) (unit 1) '
        f'(exclude_from_sim yes) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")\n'
        f'{ps}\n{pp}\n(instances (project "Readout" (path "/{page}" (reference "{design}") (unit 1)))))')
def block(name,code,x,y,w,v,left,right=(),pitch=4):
    # Физические номера контактов подписаны внутри прямоугольника.
    h=(max(len(left),len(right))-1)*pitch//2+3
    g=path((-w,-h),(w,-h),(w,h),(-w,h),(-w,-h))
    nets=[];coords=[]
    for s,rows in [(-1,left),(1,right)]:
        for i,(num,pn,n) in enumerate(rows):
            dy=i*pitch-(len(rows)-1)*pitch//2
            pinx=s*(w+3); px=x+pinx
            coords.append((str(num),pn,pinx,dy,0 if s<0 else 180,3,'passive'))
            nets.append(n)
            labeltext=(str(num)+'  '+pn if s<0 else pn+'  '+str(num))
            g+=f'(text {q(labeltext)} (at {xy(s*(w-1.3),-dy)} 0) {font(1.39,"left" if s<0 else "right")})'
            if n:
                wire((px,y+dy),(px+s*4,y+dy))
                tag(px+s*4,y+dy,n,s<0)
            else:nc(px,y+dy)
    define(name,code[0],g,coords)
    add(name,code,x,y,v,nets,x,y-h-5.8,x,y-h-2.6)
def r(x,y,a,b,v,kind='R',id=None):
    if not id:id=ref(kind)
    if kind=='C':g=path((-3,-1),(-3,1))+path((3,-1),(3,1))
    else:g=path((-3,-1),(3,-1),(3,1),(-3,1),(-3,-1))
    if kind=='F':g+=path((-3,0),(3,0))
    if kind=='C':g=path((-3,0),(-.6,0))+path((.6,0),(3,0))+path((-.6,-1.7),(-.6,1.7))+path((.6,-1.7),(.6,1.7))
    define(kind,kind,g,[('1','1',-5,0,0,2,'passive'),('2','2',5,0,180,2,'passive')])
    add(kind,id,x,y,v,[a,b],x-1,y-2.3,x+1,y-2.3,1.33,'right')
    # У разнесённых полей сохраняем свободные места над выводами.
    sheet[-1]=sheet[-1].replace(f'(property "Value" {q(v)} (at {xy(x+1,y-2.3)} 0) {font(1.33,"right")}',f'(property "Value" {q(v)} (at {xy(x+1,y-2.3)} 0) {font(1.33,"left")}')
    for s,n in [(-1,a),(1,b)]:
        wire((x+s*5,y),(x+s*9,y))
        tag(x+s*9,y,n,s<0)
    return id
def cap(x,y,a,b,v='100n'):return r(x,y,a,b,v,'C')
def head(x,y,w,n,t):
    line(x,y,x+w,y,navy,.4)
    line(x,y,x,y+5.5,blue,.83)
    text(x+2,y+3.6,n,1.94,blue,True)
    text(x+11,y+3.6,t,1.94,navy,True)
def hint(x,y,t):
    text(x,y,t,1.68,muted)
def j(code,x,y,nets,v):
    block('J'+str(len(nets)),code,x,y,6,v,[(i+1,'',z) for i,z in enumerate(nets)])

text(14,15,'Цифровой измерительный блок',3.65,navy,True)
text(14,21,'Стенд для исследования полупроводниковых приборов    /    Плата контроллера и измерительные каналы',1.85)
text(452,15,'ЭЛЕКТРОНИКА    /    02',2.4,blue,True,'right')
text(452,21,'Эскизный проект     /     Лист аппаратной части',1.85,muted,False,'right')
head(14,26,198,'01','STM32F401RE    /    Связь с компьютером и выбор режима')
head(217,26,235,'02','Индикаторы V1, V2, A1 и A2    /    SPI1, четыре линии выбора')
G='DGND';D='3V3';P='5V_IN'
j('J1',33,46,[P,G],'5 В')
j('J2',33,72,[G,'NEG','FET','LAB5'],'Режим')
block('Nucleo','M1',85,61,23,'NUCLEO-F401RE',
    [('7.6','E5V',P),('7.8','GND',G),('6.4','3V3',D),('6.6','GND',G),('5.9','PB9','SDA'),('5.10','PB8','SCL'),
     ('8.1','PA0','NEG'),('8.2','PA1','FET'),('8.3','PA4','LAB5')],
    [('5.6','PA5','SCK'),('5.4','PA7','MOSI'),('9.5','PB5','DC'),('9.3','PA10','RST'),
     ('5.3','PB6','CS_V1'),('5.2','PC7','CS_V2'),('5.1','PA9','CS_A1'),('9.8','PA8','CS_A2')])
for i,n in enumerate(['SDA','SCL','NEG','FET','LAB5','RST']):
    r(148,41+8*i,D,n,'3k3' if i<2 else '10k')
cap(191,41,P,G,'47u')
cap(191,49,D,G,'4u7')
for i,n in enumerate(['CS_V1','CS_V2','CS_A1','CS_A2']):
    r(191,57+i*8,D,n,'10k')
hint(16,87,'Контакты M1 записаны как CN.вывод. E5V через CN7.6. JP5 на 2–3, JP1 снята. USB через ST-LINK, USART2 TX.')
hint(16,92,'J2 замыкается на DGND отдельными сухими контактами. NEG — минус S1, FET — работа 2, LAB5 — работа 5.')
for i,ch in enumerate(['V1','V2','A1','A2']):
    x=249+58*i
    block('OLED','DS'+str(i+1),x,58,9,'OLED  /  '+ch,[(j+1,k,n) for j,(k,n) in enumerate(
        [('VCC',D),('GND',G),('DIN','MOSI'),('CLK','SCK'),('CS','CS_'+ch),('DC','DC'),('RES','RST')])])
    cap(x-7,81,D,G,'1u')
hint(220,87,'Четыре модуля Waveshare 0,96 дюйма, SSD1315, 128 × 64. Режим 4-wire SPI. Номера на DS1–DS4 задают контакты жгута.')
hint(220,92,'У V1 дополнительная строка для Uзи со знаком. Питание и уровни логики 3,3 В. Выбор CS активен при низком уровне.')

for idx in (1,2):
    k=str(idx)
    x=14+(idx-1)*222
    head(x,97,216,'0'+str(idx+2),f'V{k}    /    1, 10 и 30 В      •      ADS1115, адрес 0x4{idx+7}')
    p,g,s='V'+k+'P','V'+k+'N','5V_V'+k
    a,b,u,v,t,z=[n+k for n in ('INP','REF','BP','BN','AP','AN')]
    j('J'+str(idx+2),x+17,118,[p,g],'V'+k)
    # Две одинаковые цепи формируют смещение 0,1 VDD для запаса у нуля.
    for i,(net,top) in enumerate([(a,p),(b,g)]):
        for m,(n,rv) in enumerate([(top,'1M'),(s,'1M'),(g,'125k')]):
            r(x+45,111+26*i+8*m,n,net,rv)
    block('OPA2333','U'+str(2*idx-1),x+91,129,12,'OPA2333AID',
        [(3,'+IN A',a),(2,'−IN A',u),(5,'+IN B',b),(6,'−IN B',v)],
        [(8,'V+',s),(1,'OUT A',u),(7,'OUT B',v),(4,'V−',g)])
    cap(x+90,145,s,g)
    r(x+131,118,u,t,'100')
    cap(x+131,128,t,z,'100n')
    r(x+131,138,v,z,'100')
    block('ADS1115','U'+str(idx*2),x+181,130,13,'ADS1115IDGS',
        [(4,'AIN0',t),(5,'AIN1',z),(6,'AIN2',g),(7,'AIN3',g),(1,'ADDR',g if idx==1 else s)],
        [(8,'VDD',s),(9,'SDA','VD'+k),(10,'SCL','VC'+k),(2,'RDY',None),(3,'GND',g)])
    cap(x+181,148,s,g)
    hint(x+2,159,('J3 к E1+ и E1− до S1.' if idx==1 else 'J4 к V2_P и V2_N после S3.')+'   Делители 0,05 %.   AIN0 − AIN1 = Uвх / 10.   Оба усилителя включены повторителями.')
    hint(x+2,164,'Остров V'+k+' питается от PS'+k+'. Обратный провод '+g+' не соединять с DGND.   PGA   ±0,256 / ±1,024 / ±4,096 В.')
for idx in (1,2):
    x=14+(idx-1)*222
    k=str(idx)
    head(x,170,216,'0'+str(idx+4),f'A{k}    /    1, 10 и 100 мА      •      INA228, адрес 0x4{idx-1}')
    p,g,a,b='I'+k+'P','I'+k+'N','IP'+k,'IN'+k
    j('J'+str(4+idx),x+21,194,[p,g],'A'+k)
    r(x+47,194,p,g,'0R5','R','RS'+k)
    r(x+84,186,p,a,'10')
    r(x+84,202,g,b,'10')
    cap(x+84,194,a,b)
    block('INA228','U'+str(idx+4),x+133,195,13,'INA228AIDGS',
        [(10,'IN+',a),(9,'IN−',b),(8,'VBUS','IGND'),(1,'A1','IGND'),(2,'A0','IGND' if idx==1 else '5V_I')],
        [(6,'VS','5V_I'),(4,'SDA','IDATA'),(5,'SCL','ICLK'),(3,'ALERT',None),(7,'GND','IGND')])
    cap(x+183,188,'5V_I','IGND')
    if idx==1:j('J7',x+190,205,['IGND'],'E2−')
    else:cap(x+183,200,'5V_I','IGND','1u')
    hint(x+2,216,('J5.1 к F_P, J5.2 к DRAIN. Вместо A1.   J7.1 к E2−, общий провод двух INA228.' if idx==1 else 'J6.1 к X10, J6.2 к X15. Вместо A2.   При работе с диодом учесть падение на RS2.'))
    hint(x+2,221,'RS'+k+'   0,5 Ом, 0,1 %.   Отбор сигнала отдельными дорожками от площадок шунта.   Вход VBUS заземлён на IGND.')
for i,(g,s,sd,sc,n) in enumerate([('V1N','5V_V1','VD1','VC1','V1'),('V2N','5V_V2','VD2','VC2','V2'),('IGND','5V_I','IDATA','ICLK','A1 + A2')]):
    x=14+148*i
    k=str(i+1)
    head(x,227,142,'0'+str(7+i),'Питание и развязка   /   '+n)
    r(x+23,242,P,'VIN'+k,'T500m','F')
    block('TMR','PS'+k,x+72,245,13,'TMR 1-0511',[(2,'+Vin','VIN'+k),(1,'−Vin',G)],[(4,'+Vo',s),(6,'−Vo',g)])
    cap(x+23,251,'VIN'+k,G,'4u7')
    cap(x+117,246,s,g,'4u7')
    block('ISO1640','U'+str(7+i),x+72,272,13,'ISO1640BD',
        [(8,'VCC2',D),(7,'SDA2','SDA'),(6,'SCL2','SCL'),(5,'GND2',G)],
        [(1,'VCC1',s),(2,'SDA1',sd),(3,'SCL1',sc),(4,'GND1',g)])
    cap(x+23,272,D,G)
    r(x+117,262,s,sd,'4k7')
    r(x+117,272,s,sc,'4k7')
    cap(x+117,282,s,g)
line(14,290,451,290,navy,.42)
hint(15,297,'Сигналы соединены по меткам. Острова V1, V2 и I имеют отдельные преобразователи 5 В / 5 В. DGND относится только к контроллеру и USB.')
hint(15,303,'Сначала включить питание J1, затем подключить USB и включить E1 и E2. Перед снятием питания измерителя обнулить и отключить E1 и E2.')
hint(15,309,'Ток источников ограничен на уровне 10 мА. Верхний предел 100 мА оставлен для измерительной части. Номиналы конденсаторов в фарадах, резисторов в омах.')
hint(15,315,'Лист не предназначен для выпуска платы без проверки макета. Входы рассчитаны на постоянное напряжение указанной полярности.')
header=f'''(kicad_sch (version 20250114) (generator "stand") (uuid "{page}") (paper "A2")
(title_block (title "Цифровой измерительный блок") (company "Электроника    /    STM32F401RE") (rev "02")
 (comment 1 "Принципиальная схема") (comment 2 "Лабораторные работы 1, 2 и 5"))
'''
symbols='\n'.join(v.replace('(symbol "'+k+'"','(symbol "Readout:'+k+'"',1) for k,v in lib.items())
(folder/'Readout.kicad_sch').write_text(header+'(lib_symbols\n'+symbols+')\n'+'\n'.join(sheet)+'\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n','utf8')
(folder/'Readout.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "stand")\n'+'\n'.join(lib.values())+')\n','utf8')
(folder/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Readout")(type "KiCad")(uri "$'+'{KIPRJMOD}/Readout.kicad_sym")(options "")(descr "")))\n')
project={'meta':{'filename':'Readout.kicad_pro','version':1},'sheets':[[page,'Readout']]}
(folder/'Readout.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
with (folder/'Parts.csv').open('w',encoding='utf-8-sig',newline='') as fp:
    w=csv.writer(fp,delimiter=';')
    w.writerow(['Обозначение','Номинал или тип','Символ'])
    w.writerows(parts)
(folder/'pins.json').write_text(json.dumps(expected,indent=2)+'\n')


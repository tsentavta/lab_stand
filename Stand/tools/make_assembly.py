"""Собирает автономную иерархию KiCad из трёх схем. Запуск перезаписывает Assembly."""
import csv
import re
import shutil
import draw
from draw import *

folder=root/'Assembly'
folder.mkdir(exist_ok=True)
draw.counter=34000
main_id=uid()
pages={'Supply':'Питание','Selector':'Коммутация','Meters':'Измерители STM32','Displays':'Индикация'}
sheet_id={k:uid() for k in pages}
page_id={k:uid() for k in pages}
source={'Supply':('Power','Power'),'Selector':('Switching','Switching'),'Meters':('Hardware','Readout')}
display_signals=['3V3','GND_OLED','SCK','MOSI','DC','RST','CS_V1','CS_V2','CS_A1','CS_A2']
feed=['5V_IN','DGND']
power=['E1_P','E1_N','E2_P','E2_N','RANGE','RNG_N']
sense=['GND_MODE','NEG','FET','LAB5','V1_P','V1_N','V2_P','V2_N','F_P','DRAIN','KAT','SENSE','IGND']
ports={'Supply':feed+power,'Selector':power+sense,'Meters':feed+sense+display_signals,'Displays':display_signals}
# В пределах листа один иерархический вывод на одну электрическую цепь.
# Отдельные жилы для общих точек генератор сохраняет в таблице соединений.
shared={('Supply','RNG_N'):'E2_N',('Selector','V1_P'):'E1_P',('Selector','V1_N'):'E1_N',
        ('Selector','IGND'):'E2_N',('Meters','GND_MODE'):'DGND',('Meters','GND_OLED'):'DGND'}
local={'GND_MODE':'DGND','GND_OLED':'DGND'}
def port(page,n):
    if page=='Meters':
        return dict(zip(sense[4:12],['V1P','V1N','V2P','V2N','I1P','I1N','I2P','I2N'])).get(n,n)
    return local.get(n,n)
def labels(page):
    return sorted(port(page,n) for n in ports[page] if (page,n) not in shared)
def direction(page,n):
    if n=='5V_IN':return 'input'
    if n in display_signals[2:]:return 'input' if page=='Displays' else 'output'
    return 'passive'

# Разбираются только внешние узлы листа. Символы и их графика переносятся без перекодировки.
def elements(s):
    depth=0
    for m in re.finditer(r'"(?:\\.|[^"\\])*"|[()]',s):
        if m[0]=='(':
            if depth==1:start=m.start()
            depth+=1
        elif m[0]==')':
            depth-=1
            if depth==1:yield s[start:m.end()]
    assert depth==0
def read(page):
    d,b=source[page]
    s=(root/d/(b+'.kicad_sch')).read_text('utf8')
    return list(elements(s))
def loc(s):
    # Учитываем графические отрезки и начало провода.
    m=re.search(r'\((?:at|xy) (-?[\d.]+) (-?[\d.]+)',s)
    return tuple(round(float(m[k])/1.27,3) for k in [1,2]) if m else (0,0)
def ref(page,r):
    a,b=re.fullmatch(r'([A-Z]+)(\d+)',r).groups()
    if page=='Supply' and a=='J':return a+str(int(b)+100)
    if page=='Meters' and a in ('J','F','PS','R'):return a+str(int(b)+300)
    return r
def textrefs(p,s):
    if p=='Selector':
        return re.sub(r'\b(Power|Readout) J(\d)\b',lambda m:('Питание J10' if m[1]=='Power' else 'STM32 J30')+m[2],s)
    return re.sub(r'\b(?:J|R|F|PS)\d+\b',lambda m:ref(p,m[0]),s)
def instance(page,r):
    parent='/'+main_id+('/'+sheet_id[page] if page else '')
    return f'(instances (project "Assembly" (path "{parent}" (reference "{r}") (unit 1))))'
def hlabel(page,n,x,y,left=False):
    a,side=(180,'right') if left else (0,'left')
    assert n in ports[page]
    if (page,n) in shared:return
    put(f'(hierarchical_label "{port(page,n)}" (shape {direction(page,n)}) (at {xy(x,y)} {a}) '
        f'{font(1.63,side)} (uuid "{uid()}"))')
def tag(x,y,n,left=False):
    a,side=(180,'right bottom') if left else (0,'left bottom')
    put(f'(label "{n}" (at {xy(x,y)} {a}) {font(1.48,side)} (uuid "{uid()}"))')
def readout_detail(r):
    p,k=re.fullmatch(r'([A-Z]+)(\d+)',r).groups()
    k=int(k)
    if p=='J':
        return ['Вход 5 В от J10','Код работы от J4','V1 до S1 от J5','V2 после S3 от J6',
                'Цепь A1 от J7','Цепь A2 от J8','Провод от J9 к IGND'][k-1]
    if p=='DS':return 'Waveshare OLED 0,96 дюйма, SSD1315, 128 × 64, 4-wire SPI. Номера относятся к жгуту.'
    if p=='RS':return 'Шунт 0,5 Ом, 0,1 %, от 0,125 Вт. Измерительные дорожки от контактных площадок.'
    if p=='R':
        if k<=10 or k>=31:return 'Подтяжка сигнала к питанию соответствующей группы.'
        if k in [17,18,25,26] or k>=27:return 'Входной фильтр измерителя.'
        return 'Входной делитель. Допуск 0,05 %, согласованный ТКС.'
    if p=='C':
        if 3<=k<=6:return 'Развязка питания у DS'+str(k-2)+'.'
        return 'Дифференциальный фильтр.' if k in [8,11,13,15] else 'Развязка питания.'
    if p=='U':
        return ['Двойной повторитель V1','АЦП V1, адрес 0x48','Двойной повторитель V2',
                'АЦП V2, адрес 0x49','Измеритель A1, адрес 0x40','Измеритель A2, адрес 0x41',
                'Изолятор I²C для V1','Изолятор I²C для V2','Изолятор I²C для A1 и A2'][k-1]
    return {'M':'Модуль STM32F401RE с USB через ST-LINK. Питание E5V.',
            'PS':'Изолированный DC/DC 5 В / 5 В для измерительной группы.',
            'F':'Плавкая вставка с задержкой, 500 мА.'}[p]
def remap(page,s):
    old=re.search(r'\(property "Reference"\s+"([^"]+)"',s)[1]
    new=ref(page,old)
    s=s[:s.index('(instances ')]
    if page in ('Meters','Displays'):s+=prop('Описание',readout_detail(old),*loc(s),True)
    s=s.replace(f'(property "Reference" "{old}"',f'(property "Reference" "{new}"')
    s=re.sub(r'\(property "Описание" ("(?:\\.|[^"\\])*")',lambda m:'(property "Описание" '+textrefs(page,m[1]),s)
    return s+prop('В исходной схеме',old, *loc(s),True)+instance(page,new)+')'

def template(page):
    data=read(page)
    for s in data:
        kind=s[1:].split(None,1)[0]
        if kind in ('version','generator','uuid','paper','title_block','sheet_instances','embedded_fonts','lib_symbols'):continue
        x,y=loc(s)
        if page=='Meters' and 25<y<96 and x>=217:
            # Весь участок четырёх индикаторов, включая их конденсаторы, вынесен на лист 5.
            continue
        if kind=='symbol':s=remap(page,s)
        if kind=='text':
            if 'ЭЛЕКТРОНИКА' in s:
                s=re.sub(r'ЭЛЕКТРОНИКА[^"]+',f'ЭЛЕКТРОНИКА    /    08     •     0{list(pages).index(page)+2}',s)
            s=textrefs(page,s)
            if page=='Supply':
                s=s.replace('P0','DGND').replace('S2.3','S2.C3')
                s=s.replace('DGND — возврат только первичной цепи. Q1 включён стоком к J101.',
                            'DGND — возврат входа 5 В. Q1 защищает ветвь J101.')
            if page=='Selector':
                s=s.replace('От источников Power','От источников питания').replace('К измерителю Readout     /     STM32','К измерителю STM32')
            if page=='Meters':
                s=s.replace('Эскизный проект     /     Лист аппаратной части','Измерительные цепи и связь с индикацией')
                s=s.replace('DGND относится только к контроллеру и USB.','DGND — возврат первичного питания, контроллера и USB.')
                s=s.replace('Ток источников ограничен на уровне 10 мА.','Предел тока источников 10 мА после настройки.')
        if page=='Supply':
            s=s.replace('(label "P0"','(label "DGND"').replace('"S2.3"','"S2.C3"')
            if kind=='label' and ('"VIN"' in s or x==417 or (x,y)==(100,73)):continue
            if kind=='wire' and f'(xy {xy(32,53)}) (xy {xy(50,53)})' in s:
                wire((32,53),(41,53),(50,53))
                dot(41,53)
                continue
        if page=='Selector' and kind=='label' and 46<=y<=68 and x not in [250,442]:
            continue
        put(s)
    return next(s for s in data if s.startswith('(lib_symbols'))

def decorate(s):
    return s.replace('(exclude_from_sim no)','(exclude_from_sim yes)').replace('(in_bom no)','(in_bom yes)').replace('(on_board no)','(on_board yes)')
def library():
    g=path((-5,-9),(-5,9),(5,9),(5,-9),(-5,-9))
    for k,y in enumerate([-5,5],1):g+=circ(1,y,1)+st(-2,y,str(k))
    sym('In5','J',g,[('5V',9,-5,180,7),('GND',9,5,180,7)])
    g=path((-12,-21),(-12,21),(12,21),(12,-21),(-12,-21))
    pp=[]
    for j,z in enumerate(display_signals):
        y=-18+j*4
        z=local.get(z,z)
        g+=st(-9,y,str(j+1),1.5)+st(2,y,z,1.52)
        pp.append((z,-15,y,0,3))
    sym('OLED10','J',g,pp)
    for name in lib:lib[name]=decorate(lib[name])
    (folder/'AssemblyIO.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "stand")\n'+'\n'.join(lib.values())+')\n','utf8')
    for d,b in source.values():shutil.copyfile(root/d/(b+'.kicad_sym'),folder/(b+'.kicad_sym'))
    entries=[]
    for name in ['AssemblyIO','Power','Switching','Readout']:
        entries.append(f'(lib (name "{name}")(type "KiCad")(uri "\u0024{{KIPRJMOD}}/{name}.kicad_sym")(options "")(descr ""))')
    (folder/'sym-lib-table').write_text('(sym_lib_table (version 7)\n'+'\n'.join(entries)+')\n','utf8')

def newpart(page,name,r,x,y,v,rx,ry,info):
    pp=''.join(f'(pin "{i+1}" (uuid "{uid()}"))' for i in range(len(pins[name])))
    put(f'(symbol (lib_id "AssemblyIO:{name}") (at {xy(x,y)} 0) (unit 1) '
        f'(exclude_from_sim yes) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")\n'
        +prop('Reference',r,rx,ry)+prop('Value',v,rx,ry+3.7)+prop('Описание',info,x,y,True)
        +pp+instance(page,r)+')')
def save(page,existing='',extra=None):
    filename=page or 'Assembly'
    title=pages.get(page,'Лабораторный стенд')
    u=page_id.get(page,main_id)
    paper='A3' if page=='Displays' else 'A2'
    header=f'''(kicad_sch (version 20250114) (generator "stand") (uuid "{u}") (paper "{paper}")
(title_block (title "{title}") (rev "08") (company "Электроника    /    Лабораторный стенд")
(comment 1 "Схема электрическая принципиальная") (comment 2 "Лабораторные работы 1, 2 и 5"))
'''
    ll=[existing[:-1] if existing else '(lib_symbols']
    if extra:ll.append(lib[extra].replace('(symbol "'+extra+'"','(symbol "AssemblyIO:'+extra+'"',1))
    ll.append(')')
    tail='' if page else '(sheet_instances (path "/" (page "1")))'
    out=header+'\n'.join(ll)+'\n'+'\n'.join(sheet)+'\n'+tail+'\n(embedded_fonts no))\n'
    if page:assert sorted(re.findall(r'\(hierarchical_label "([^"]+)"',out))==labels(page),page
    (folder/(filename+'.kicad_sch')).write_text(out,'utf8')
    sheet.clear()


def supply():
    page='Supply'
    ll=template(page)
    wire((41,53),(41,45))
    hlabel(page,'5V_IN',41,45)
    wire((100,73),(106,73))
    hlabel(page,'DGND',106,73)
    for i,base in [(1,89),(2,190)]:
        for dy,s,d in [(34,'P',-8),(64,'N',8)]:
            y=base+dy
            wire((426,y),(426,y+d))
            dot(426,y)
            hlabel(page,f'E{i}_{s}',426,y+d,True)
    wire((172,271),(172,258))
    dot(172,271)
    hlabel(page,'RANGE',172,258,True)
    save(page,ll)

def selector():
    ll=template('Selector')
    indices=iter(ports['Selector'])
    for xx,m in [(25,2),(71,2),(117,2),(171,4),(221,2),(269,2),(317,2),(365,2),(413,1)]:
        for i in range(m):
            n=next(indices)
            yy=57+6*i-3*(m-1)
            hlabel('Selector',n,xx+29,yy)
    save('Selector',ll)

def oled_header(page,x,y,r):
    newpart(page,'OLED10',r,x,y,'2 x 5',x,y-28,'Разъём с ключом, десять контактов, шаг 2,54 мм. Нумерация по парам 1–2, 3–4, 5–6, 7–8, 9–10.')
    for j,n in enumerate(display_signals):
        a=y-18+j*4
        if (page,n) in shared:
            wire((x-15,a),(x-28,a))
            tag(x-28,a,'DGND',True)
            continue
        wire((x-15,a),(x-40,a))
        hlabel(page,n,x-40,a,True)

def meters():
    ll=template('Meters')
    panel(217,452,26,94,'02','Межлистовые соединения     /     Питание, коммутация и индикация')
    for x,labeltext in [(220,'Ввод и режим'),(283,'Входы измерителей'),(363,'Индикация   •   к J401')]:
        text(x,36,labeltext,1.8,blue,True)
    for x,rows in [
        (220,[(301,feed,feed),(302,sense[:4],['DGND','NEG','FET','LAB5']),(303,sense[4:6],['V1P','V1N'])]),
        (283,[(304,sense[6:8],['V2P','V2N']),(305,sense[8:10],['I1P','I1N']),
              (306,sense[10:12],['I2P','I2N']),(307,sense[12:],['IGND'])])]:
        y=43
        for connector,names,nets in rows:
            for j,(n,target) in enumerate(zip(names,nets),1):
                text(x,y,f'J{connector}.{j}',1.55,muted)
                if ('Meters',n) not in shared:
                    wire((x+14,y),(x+34,y))
                    tag(x+14,y,target)
                    hlabel('Meters',n,x+34,y)
                else:text(x+14,y,'DGND   /   J301.2',1.56,navy)
                y+=5
            y+=2
    line(349,36,349,91,'161 181 195',.18)
    oled_header('Meters',430,66,'J308')
    text(357,91,'SPI1    •    Контакты 1–10 соединить с J401 по номерам.',1.58)
    save('Meters',ll,'OLED10')

def displays():
    page='Displays'
    source_data=read('Meters')
    ll=next(s for s in source_data if s.startswith('(lib_symbols'))
    ll='(lib_symbols\n'+'\n'.join(s for s in elements(ll) if s.startswith(('(symbol "Readout:C"','(symbol "Readout:OLED"')))+')'
    def relocate(r,x,y):
        s=next(z for z in source_data if z.startswith('(symbol ') and '(property "Reference" "'+r+'"' in z)
        ox,oy=loc(s)
        def move(m):
            return '(at '+xy(float(m[1])/1.27+x-ox,float(m[2])/1.27+y-oy)+' '
        put(re.sub(r'\(at ([\d.]+) ([\d.]+) ',move,remap(page,s)))
    text(14,15,'Цифровая индикация',3.65,navy,True)
    text(14,22,'Четыре модуля OLED    /    Питание 3,3 В    /    SPI1    /    Общие линии данных и раздельный выбор',1.83)
    text(316,15,'ЭЛЕКТРОНИКА    /    08     •     05',2.08,blue,True,'right')
    panel(14,106,30,107,'01','Жгут от STM32')
    oled_header(page,84,71,'J401')
    text(17,99,'J308 → J401     •     10 жил, контакт 1 к 1',1.82,blue,True)
    panel(14,106,113,188,'02','Линии контроллера')
    for k,(a,b,c) in enumerate([
      ('SCK','PA5','Синхронизация'),('MOSI','PA7','Данные'),('DC','PB5','Данные / команда'),
      ('RST','PA10','Сброс'),('CS_V1','PB6','Выбор DS1'),('CS_V2','PC7','Выбор DS2'),
      ('CS_A1','PA9','Выбор DS3'),('CS_A2','PA8','Выбор DS4')]):
        y=127+k*7.5
        text(18,y,a,1.72,navy,True)
        text(43,y,b,1.72,blue)
        text(62,y,c,1.69)
    for k,ch in enumerate(['V1','V2','A1','A2']):
        l=113+(k%2)*104
        top=30+(k//2)*83
        t=['Напряжение E1','Напряжение V2','Ток стока','Ток вставки'][k]
        panel(l,l+99,top,top+75,'0'+str(k+3),ch+'    /    '+t)
        x,y=l+56,top+37
        relocate('DS'+str(k+1),x,y)
        for j,s in enumerate(['3V3','DGND','MOSI','SCK','CS_'+ch,'DC','RST']):
            yy=y+4*j-12
            wire((x-12,yy),(x-31,yy))
            tag(x-31,yy,s,True)
        relocate('C'+str(k+3),x+18,y+20)
        wire((x+13,y+20),(x+3,y+20))
        wire((x+23,y+20),(x+30,y+20))
        tag(x+3,y+20,'3V3',True)
        tag(x+30,y+20,'DGND')
        line(l+4,top+62,l+95,top+62,'171 189 200',.16)
        text(l+4,top+68,['Модуль E1 и знак Uзи по S1','В работе 2 учесть шунт A1','Вход J305     •     1 / 10 / 100 мА',
                         'Вход J306     •     1 / 10 / 100 мА'][k],1.77,navy,True)
    text(14,197,'DS1–DS4    •    Waveshare 0,96″, SSD1315, 128 × 64. Номера выводов относятся к жгуту. Сверить маркировку модулей до подключения.',1.66)
    text(14,205,'Выбор CS активен при низком уровне. Не выбирать два модуля одновременно.',1.65)
    text(14,212,'C3–C6 расположить у разъёмов экранов. Проверить ток 3,3 В при включении всех пикселей.',1.63)
    text(14,219,'Показания и пределы формирует прошивка. Программирование модуля M1 в эту схему не входит.',1.55,orange)
    save(page,ll,'OLED10')


def top():
    def block(page,left,right,connections):
        ident=sheet_id[page]
        y1,y2=88,224
        assert sorted(n for n,_,_,_ in connections)==sorted(ports[page])
        p=''
        for n,x,y,angle in connections:
            if (page,n) in shared:continue
            align='left' if angle in (180,270) else 'right'
            p+=f'(pin "{port(page,n)}" {direction(page,n)} (at {xy(x,y)} {angle}) (uuid "{uid()}") {font(1.95,align)})\n'
        num=list(pages).index(page)+2
        put(f'(sheet (at {xy(left,y1)}) (size {xy(right-left,y2-y1)}) (exclude_from_sim yes) (in_bom yes) (on_board yes) (dnp no) '
            f'(stroke (width 0.4) (type solid) (color {navy} 1)) (fill (color 0 0 0 0)) (uuid "{ident}")\n'
            f'(property "Sheetname" "{pages[page]}" (at {xy(left,y1-1.6)} 0) {font(2.62,"left bottom",navy,True)})\n'
            f'(property "Sheetfile" "{page}.kicad_sch" (at {xy(left,y2+1.6)} 0) {font(1.68,"left top",muted)})\n'
            f'{p}(instances (project "Assembly" (path "/{main_id}" (page "{num}")))))')
        text(right,y1-3.5,f'0{num}',2.4,blue,True,'right')
    def edge(xx,yy,names,angle):return [(n,xx,y,angle) for n,y in zip(names,yy)]
    def links(a,b,ys,groups,first,second,signals):
        for y,n in zip(ys,signals):
            if (first,n) in shared:
                wire((a+10,y),(b,y))
                tag(a+10,y,shared[first,n])
            elif (second,n) in shared:
                wire((a,y),(b-10,y))
                tag(b-10,y,shared[second,n],True)
            else:
                wire((a,y),(b,y))
                if n in ('E1_P','E1_N','E2_N'):tag(a+3,y,n)
        for k,r in groups:
            text((a+b)/2,ys[k]-3.6,r,1.56,blue,True,'')
    text(14,15,'Лабораторный стенд   /   Электроника',3.96,navy,True)
    text(14,23,'Схема электрическая принципиальная     •     Работы 1, 2 и 5     •     Межблочные соединения',2.08)
    text(452,15,'ЭЛЕКТРОНИКА    /    08     •     01',2.34,blue,True,'right')
    text(452,23,'Пять листов    /    Общая схема',1.85,muted,False,'right')
    line(14,29,453,29,navy,.46)
    newpart('','In5','J10',23,50,'5 V',23,33.5,'Ввод стенда. Двухконтактный разъём с ключом, 5 В, не менее 3 А. 1 плюс, 2 возврат.')
    wire((32,45),(66,45),(293,45),(293,88))
    wire((32,55),(55,55),(282,55),(282,88))
    wire((66,45),(66,88))
    wire((55,55),(55,88))
    dot(66,45)
    dot(55,55)
    tag(37,45,'5V_IN')
    tag(37,55,'DGND')
    text(79,39,'Внешний стабилизированный источник 5 В   /   Резерв 3 А',2.09,navy,True)
    text(79,63,'Две пары от J10     •     J101 к источникам E1 и E2     •     J301 к плате измерителей',1.92)
    text(79,70,'Общий возврат DGND только на первичной стороне. Полюса E1 и E2 соединяет панель по схеме выбранной работы.',1.8)
    panel(312,453,36,73,'','Порядок включения')
    for i,desc in enumerate(['Проверить сборку. Обнулить и отключить E1 и E2.',
                             'Подать 5 В. Затем подключить USB к ST-LINK.',
                             'Выбрать работу и знак S1. Включить нужные выходы.']):
        text(317,49+8*i,str(i+1),1.9,blue,True)
        text(326,49+8*i,desc,1.87)
    a=[119,128,154,163,189,198]
    b=[102,110,118,126,139,147,160,168,181,189,202,210,218]
    c=[111,120,136,145,154,163,179,188,197,206]
    block('Supply',14,89,[('DGND',55,88,90),('5V_IN',66,88,90)]+edge(89,a,power,0))
    block('Selector',130,201,edge(130,a,power,180)+edge(201,b,sense,0))
    block('Meters',245,326,[('DGND',282,88,90),('5V_IN',293,88,90)]+edge(245,b,sense,180)+edge(326,c,display_signals,0))
    block('Displays',368,453,edge(368,c,display_signals,180))
    links(89,130,a,[(0,'J102  /  J1'),(2,'J103  /  J2'),(4,'J104  /  J3')],'Supply','Selector',power)
    links(201,245,b,[(0,'J4  /  J302'),(4,'J5  /  J303'),(6,'J6  /  J304'),(8,'J7  /  J305'),(10,'J8  /  J306')],'Selector','Meters',sense)
    text(223,215.1,'J9  /  J307',1.55,blue,True,'')
    links(326,368,c,[(0,'J308  /  J401'),(2,'SPI1'),(6,'Выбор OLED')],'Meters','Displays',display_signals)
    for y,h,sub in [(118,'E1   /   0…10 В','Смещение затвора'),(153,'E2   /   0…10 или 25 В','Питание нагрузки'),
                    (188,'S2.C3','Диапазон E2')]:
        text(20,y,h,2.,navy,True)
        text(20,y+7,sub,1.79)
    text(20,215,'Раздельная настройка тока',1.76,blue,True)
    for y,h,sub in [(114,'S1','Знак Uзи'),(144,'S2–S4','Работа 1, 2, 5'),(175,'X1–X3','Вставка A4'),(202,'X10–X20','Вставка A3 / A5')]:
        text(164,y,h,1.89,blue,True,'')
        text(164,y+6,sub,1.66,muted,False,'')
    text(286,121,'M1',2.25,blue,True,'')
    text(286,128,'NUCLEO-F401RE',1.73,navy,True,'')
    for y,h,sub in [(148,'V1   /   V2','ADS1115'),(176,'A1   /   A2','INA228'),(204,'USB','ST-LINK')]:
        text(286,y,h,1.92,navy,True,'')
        text(286,y+6,sub,1.67,muted,False,'')
    text(411,102,'4 × OLED',2.37,blue,True)
    text(411,109,'3,3 В   /   SPI1',1.83)
    for i,(name,desc) in enumerate([('DS1    V1','E1 и знак Uзи'),('DS2    V2','Напряжение'),
                                   ('DS3    A1','Ток стока'),('DS4    A2','Ток вставки')]):
        y=131+i*24
        text(411,y,name,2.01,navy,True)
        text(411,y+7,desc,1.76)
    for i,(title,rows) in enumerate([
      ('Работа 1    /    Диоды',['A3     XP1 к X11, XP2 к X10','JP1     X13–X14      •      JP2     X19–X20',
         'R1     1 кОм между X16 и X17','E2     до 25 В      •      Ток через A2']),
      ('Работа 2    /    Полевые транзисторы',['A4     X1 затвор, X2 сток, X3 исток','E1     до 10 В      •      Для КП303 S1 «Минус»',
         'E2     до 10 В      •      Ток через A1','V2     На входе A1 относительно X3']),
      ('Работа 5    /    Диодное включение',['A5     XP1 к X11, XP3 к X10','XP2   Выбор вывода матрицы КР198НТ1А',
         'JP1, JP2 и R1 установить как в работе 1','Только прямые режимы на макете'])]):
        x=14+149*i
        panel(x,x+141,238,285,'0'+str(i+1),title)
        for k,t in enumerate(rows):text(x+4,252+8.6*k,t,1.97)
    text(15,295,'Перед сменой работы, знака или вставки обнулить E1 и E2 и перевести SW101 и SW201 в OFF.',2.12,navy,True)
    text(15,303,'V2 около нуля не подтверждает отключение E2. Ограничители тока настроить до подключения образцов.',1.91,orange,True)
    text(15,311,'Пары разъёмов на линиях указаны слева направо. Нумерация жил прямая. Контакт 1 соединён с контактом 1.',1.87)
    text(15,318,'RNG_N вернуть отдельной жилой к J104.2. IGND соединить с E2_N на панели. Не соединять их с DGND.',1.86)
    save('','', 'In5')
    project={'meta':{'filename':'Assembly.kicad_pro','version':1},'sheets':[[main_id,'Assembly']]+[[sheet_id[k],v] for k,v in pages.items()]}
    (folder/'Assembly.kicad_pro').write_text(json.dumps(project,indent=2,ensure_ascii=False)+'\n','utf8')

if __name__=='__main__':
    library()
    top()
    supply()
    selector()
    meters()
    displays()
    print(folder/'Assembly.kicad_pro')


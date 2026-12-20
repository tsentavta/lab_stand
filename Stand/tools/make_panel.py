"""Векторная лицевая панель и чертежи 09. Размеры и координаты в мм."""
from panel_layout import *
from math import radians, sin, cos, pi
from html import escape
import csv
import ezdxf
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

for f,face in [('R','arial'),('B','arialbd'),('M','consolab')]:
    pdfmetrics.registerFont(TTFont(f,str(Path(os.environ['WINDIR'])/'Fonts'/(face+'.ttf'))))

navy='#132C3C'
dark='#142D3D'
ink='#203C4B'
muted='#476574'
line='#A5B7BD'
pale='#E1E9EB'
paper='#F4F6F3'
teal='#007268'
mint='#61E0C4'
yellow='#FFC667'
rust='#A34519'
white='#FFFFFF'
black='#091822'
blue='#225786'
red='#C33732'
class Pen:
    def __init__(self,doc,ox=0,oy=0,k=1):
        self.c=doc
        self.svg=[]
        self.k=k
        self.ox=ox
        self.oy=oy
    def xy(self,x,y):
        return (self.ox+x*self.k)*mm,self.c._pagesize[1]-(self.oy+y*self.k)*mm
    def attr(self,f,s,l,dash=False):
        c=self.c
        c.setLineWidth(l*self.k*mm)
        c.setFillColor(HexColor(f or white))
        c.setStrokeColor(HexColor(s or white))
        c.setDash([d*mm*self.k for d in dash] if dash else [])
        c.setLineJoin(1)
        return f'fill="{f or "none"}" stroke="{s or "none"}" stroke-width="{l}"'+(' stroke-dasharray="'+' '.join(map(str,dash))+'"' if dash else '')
    def rect(self,x,y,w,h,f=None,s=None,l=.35,r=0,dash=False):
        attrs=self.attr(f,s,l,dash)
        k=self.k*mm
        self.c.roundRect(*self.xy(x,y+h),w*k,h*k,r*k,stroke=int(bool(s)),fill=int(bool(f)))
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" {attrs}/>')
    def dot(self,x,y,r,f=None,s=None,l=.35):
        a=self.attr(f,s,l)
        self.c.circle(*self.xy(x,y),r*self.k*mm,stroke=int(bool(s)),fill=int(bool(f)))
        self.svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" {a}/>')
    def path(self,pts,s=ink,l=.45,dash=False,f=None):
        a=self.attr(f,s,l,dash)
        p=self.c.beginPath()
        p.moveTo(*self.xy(*pts[0]))
        for xy in pts[1:]:
            p.lineTo(*self.xy(*xy))
        if f:p.close()
        self.c.drawPath(p,stroke=int(bool(s)),fill=int(bool(f)))
        v=' '.join(f'{x},{y}' for x,y in pts)
        tag='polygon' if f else 'polyline'
        self.svg.append(f'<{tag} points="{v}" {a}/>')
    def text(self,x,y,t,size=4,f=ink,weight='R',a='middle'):
        t=str(t)
        font='Consolas' if weight=='M' else 'Arial'
        level=400 if weight=='R' else 700
        self.c.setFillColor(HexColor(f))
        self.c.setFont(weight,size*self.k*mm)
        fun={'start':self.c.drawString,'middle':self.c.drawCentredString,'end':self.c.drawRightString}[a]
        fun(*self.xy(x,y),t)
        self.svg.append(f'<text x="{x}" y="{y}" fill="{f}" font-family="{font}" font-weight="{level}" font-size="{size}" text-anchor="{a}">{escape(t)}</text>')
    def svgout(self,name):
        (OUT/name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{L}mm" viewBox="0 0 {W} {L}" stroke-linejoin="round">\n'+'\n'.join(self.svg)+'\n</svg>',encoding='utf8')

def ray(x,y,d,a):
    return (x+d*sin(radians(a)),y-d*cos(radians(a)))

def knob(p,x,y,r,a,accent):
    p.dot(x+.7,y+1.4,r+.35,'#97A5A9')
    p.dot(x,y,r,black)
    for i in range(0,360,6):
        p.path([ray(x,y,r-2.1,i),ray(x,y,r-.46,i)],'#50616B',.55)
    p.dot(x,y,r-2,'#263B46','#60737B',.28)
    p.dot(x,y,r-3.1,'#1D303B','#0E202B',.45)
    p.path([ray(x,y,r*.44,a),ray(x,y,r-.6,a)],accent,1.7)

def jack(p,x,y,f):
    p.dot(x+.48,y+.75,5.2,'#B4C1C2')
    p.dot(x,y,5,f,black,.32)
    p.dot(x,y,3.75,None,'#B5BFC5',.29)
    p.dot(x,y,2.6,'#C8D4D7',black,.24)
    p.dot(x,y,2,black)

def panel(p,shown=True):
    t,b,o,v=p.text,p.rect,p.dot,p.path
    b(0,0,W,L,paper)
    b(0,0,W,74,navy)
    b(0,73,W,1,teal)
    # Диод в шапке и две группы приборов.
    v([(21,12),(35,12)],mint,.9)
    v([(25,8.4),(25,15.6),(31,12)],mint,.45,False,mint)
    v([(31,8.4),(31,15.6)],mint,.9)
    t(40,14.2,'ПОЛУПРОВОДНИКОВЫЕ ПРИБОРЫ',6.15,white,'B','start')
    t(439,14,'ЛАБОРАТОРНЫЙ СТЕНД     /     01    02    05',4.35,'#BED4DC','B','end')
    v([(21,22),(439,22)],'#547281',.32)
    ds=[('V1','Напряжение E1','0,000','Uзи  0,000 В'),('V2','Цепь образца','0,000','1 В    АВТО'),
        ('A1','Ток стока','0,000','1 мА   АВТО'),('A2','Ток вставки','—','РАБОТА 2')]
    for i,(code,label,val,sub) in enumerate(ds):
        a=byref[f'DS{i+1}']
        x,y=a.x,a.y
        if i:v([(x-32,30),(x-32,62)],'#506D7C',.4)
        b(x-21,y-15,42,30,black,'#547281',.5,2)
        b(x-15.2,y-9.2,30.4,18.4,None,'#314F60',.38,2)
        if shown:
            b(x-14,y-8,28,16,'#02090D',r=1.5)
            t(x,y+.5,val,5.7,white,'M')
            t(x,y+4.55,sub,2.13,white,'M')
        col=mint if i<2 else yellow
        t(x+27,44.9,code,9.4,white,'B','start')
        t(x+43,44.9,'В' if i<2 else 'мА',5,col,'B','start')
        t(x+27,53.7,label,4.15,'#D9E7EB','R','start')
    # Контуры полей и контактная схема. Пунктир обозначает съёмные детали.
    for x,w,tag,title in [(20,135,'02','Полевой транзистор'),(170,270,'01  /  05','Диоды и транзисторы в диодном включении')]:
        b(x,83,w,127,None,line,.42,2.8)
        tw=19 if x==20 else 32
        b(x+5,87,tw,10,teal if x==20 else navy,r=1.45)
        t(x+5+tw/2,94,tag,5,white,'B')
        t(x+10+tw,94,title,5.4,navy,'B','start')
    b(29,111,92,80,'#E7F2EE',teal,.4,2.6,[2.2,1.55])
    b(182,111,76,80,'#E8EEF0',muted,.4,2.6,[2.2,1.55])
    t(36,122,'A4',6,teal,'B','start')
    t(134.5,133.5,'Сток',4.4,ink,'B')
    t(134.5,171.5,'Исток',4.4,ink,'B')
    t(46,166,'Затвор',4.4,teal,'B')
    # Условное изображение прибора с изолированным затвором не определяет тип канала.
    v([(46,151),(70,151)],teal,.82)
    v([(70,141),(70,161)],teal,.82)
    o(74,151,16.5,None,teal,.45)
    for start in (139,148,157):
        v([(75,start),(75,start+6)],teal,1.15)
    v([(103,132),(75,132),(75,142)],teal,.82)
    v([(103,170),(75,170),(75,160)],teal,.82)
    t(87.5,203,'X1 — З     /     X2 — С     /     X3 — И',4.15,teal,'B')
    t(189,122,'A3  /  A5',5.2,navy,'B','start')
    t(220,151,'ВСТАВКА',4,muted,'B')
    t(220,157,'38 мм',3.65,muted)
    t(220,203,'A5   •   только прямое включение',3.8,rust,'B')
    for a in [[(220,132),(220,112),(363,112)],[(382,112),(413,112),(413,143)],
               [(220,170),(220,193),(314,193)],[(333,112),(333,193),(354,193)],
               [(413,162),(413,193),(383,193)]]:
        v(a,ink,.72)
    for x,y,txt in [(275,112,'A2'),(333,151,'V2')]:
        o(x,y,9,paper,ink,.67)
        t(x,y+1.9,txt,5.4,ink,'B')
    t(339,137,'−',5.4,ink,'B')
    t(339,168,'+',5.4,ink,'B')
    # Знаки полюсов E2 печатаются без кружков, чтобы не имитировать гнёзда.
    t(368.5,195,'+  E2  −',5.5,navy,'B')
    for i,j in ((13,14),(16,17),(19,20)):
        v([sockets[i][:2],sockets[j][:2]],rust,.82,[1.7,1])
    t(323.5,181.5,'JP1',4.65,rust,'B')
    t(400,154.2,'JP2',4.65,rust,'B','end')
    t(372.5,127,'R1   1 кОм',4.65,rust,'B')
    t(279,149,'СЪЁМНЫЕ',3.5,rust,'B')
    v([(266,154),(292,154)],rust,.75,[2,1.3])
    t(279,161,'JP1  /  R1  /  JP2',3.65,rust,'B')
    labels={1:(46,141),2:(103,122),3:(103,184),10:(235,133.5),11:(235,171.5),
            12:(275,205),13:(314,205),14:(333,205),15:(322,125),
            16:(363,101.3),17:(382,101.3),18:(425,114),19:(425,145),20:(425,164)}
    for n,(x,y,_) in sockets.items():
        tx,ty=labels[n]
        t(tx,ty,'X'+str(n),4.4,ink,'B')
        if shown:
            jack(p,x,y,{1:teal,2:red,3:black,10:blue,11:red,12:red,13:red,14:red,
                        15:blue,16:blue,17:black,18:black,19:black,20:black}[n])
    b(0,219,W,67,'#DFE8EA')
    v([(0,219),(W,219)],line,.42)
    for x in (143,230,317):
        v([(x,225),(x,280)],line,.48)
    for x,sw,name,legend in [(93,40,'E1','0–10 В    /    № 2'),(367,420,'E2','0–25 В    /    № 2 до 10 В')]:
        t(x,282,name+'    '+legend,4.1,ink,'B')
        t(sw,230,'ВЫХОД '+name,4.8,navy,'B')
        t(sw,242,'ВКЛ',4.3,teal,'B')
        t(sw,273,'ВЫКЛ',4.3,ink,'B')
        for sign in (-1,1):
            v([ray(x,255,20,sign*a) for a in range(27,126)],muted,.55)
        v([(x+18,262),(x+16,267),(x+21,265)],muted,.2,False,muted)
        t(x+(28 if name=='E1' else -28),230,'10 об.',4,muted,'B')
        for a,s in [(-139,'−'),(139,'+')]:
            tx,ty=ray(x,255,23,a)
            t(tx,ty+1.6,s,5,navy,'B')
        if shown:
            knob(p,x,255,17,-133,mint if name=='E1' else yellow)
            o(sw+.4,255.7,6.3,line)
            o(sw,255,6,'#90A1AB',ink,.43)
            o(sw,255,4,black)
            v([(sw,255),(sw,261)],'#C4D0D6',4.3)
            o(sw,261,2.75,navy,muted,.5)
    for x,a,name,angles,words in [(185,-15,'S1    ПОЛЯРНОСТЬ E1',(-15,15),('−','+')),
                                  (275,0,'S2 – S4    НОМЕР РАБОТЫ',(-30,0,30),('1','2','5'))]:
        t(x,282,name,4.15,navy,'B')
        for d,word in zip(angles,words):
            tx,ty=ray(x,255,30,d)
            t(tx,ty+1.9,word,6.25,teal if word=='2' else navy,'B')
            v([ray(x,255,14,d),ray(x,255,25,d)],ink,.68)
        if shown:knob(p,x,255,13,a,white)
    b(0,286,W,19,navy)
    t(22,297.5,'ПЕРЕКЛЮЧЕНИЕ',4.4,yellow,'B','start')
    t(72,297.5,'Сначала обнулите E1 и E2 и отключите оба выхода.',4.45,white,'R','start')
    t(438,297.5,'Гнёзда 4 мм     /     Ограничение тока каждого канала 10 мА',4.3,white,'R','end')
    for a in items:
        x,y=a.x,a.y
        if not shown:
            if a.kind=='oled':b(x-14,y-8,28,16,white,r=1.5)
            else:o(x,y,a.cut/2,white)
        elif a.kind=='screw':
            o(x,y,3,'#9DB0BC',black,.3)
            o(x,y,1.52,'#4D6270')
            v([(x-1,y+1),(x+1,y-1)],black,.55)

def dimension(p,x,y,x2,y2,label):
    dx,dy=x2-x,y2-y
    n=hypot(dx,dy)
    u,v=dx/n,dy/n
    p.path([(x,y),(x2,y2)],teal,.25)
    for a,b,s in [(x,y,1),(x2,y2,-1)]:
        p.path([(a,b),(a+3*s*u-v*.6,b+3*s*v+u*.6),(a+3*s*u+v*.6,b+3*s*v-u*.6)],teal,.1,False,teal)
    if abs(v)>.5:p.text(x-2,(y+y2)/2+1.3,label,3.7,teal,'B','end')
    else:p.text((x+x2)/2,(y+y2)/2-1.6,label,3.7,teal,'B')

def head(c,n,title,desc,wide=False):
    w,h=(594,420) if wide else (420,297)
    c.setPageSize((w*mm,h*mm))
    c.bookmarkPage('s'+str(n))
    c.addOutlineEntry(title,'s'+str(n))
    p=Pen(c)
    p.text(15,15,title,7,navy,'B','start')
    p.text(w-15,14,'РЭС     /     СТЕНД  09      •      '+desc+'      /      0'+str(n),4.15,teal,'B','end')
    p.path([(15,21),(w-15,21)],line,.35)
    return p
def foot(p,y,left,right,w=420):
    p.path([(15,y-6),(w-15,y-6)],line,.35)
    p.text(15,y,left,3.9,muted,'R','start')
    p.text(w-15,y,right,3.9,teal,'B','end')
def key(p,x,y,t):
    p.text(x,y,t,4.65,navy,'B','start')
def rows(p,x,y,lines,gap=6.5,sz=3.9):
    for i,s in enumerate(lines):
        p.text(x,y+i*gap,s,sz,ink,'R','start')

def case(c):
    p=head(c,2,'Корпус и монтажные зоны','ГАБАРИТЫ   •   мм')
    t,b,v=p.text,p.rect,p.path
    key(p,16,33,'01    Вид справа, передняя стенка слева    /    1 : 2')
    # Разрез в системе дна. Координаты на чертеже от передней грани.
    ox,oy=41,119
    X=lambda a: ox+a*.5
    Z=lambda a: oy-a*.5
    v([(X(0),Z(0)),(X(0),Z(FRONT)),(X(D),Z(BACK)),(X(D),Z(0))],ink,.52,False,'#F1F5F6')
    v([(X(0),Z(FRONT)),(X(D),Z(BACK))],teal,1.12)
    v([(X(0),Z(0)),(X(D),Z(0))],ink,1)
    def side(x,y):
        return X(x*COS-y*SIN),Z(FRONT+x*SIN+y*COS)
    for a,back,front in [(byref['S2-S4'],36,26),(byref['X17'],15,10),(byref['DS1'],44,24)]:
        u=L-a.y
        v([side(u-back/2,-T),side(u+back/2,-T),side(u+back/2,-a.depth),side(u-back/2,-a.depth)],muted,.35,[1.3,1],'#D9E4E9')
        if a.rise:v([side(u-front/2,0),side(u+front/2,0),side(u+front/2,a.rise),side(u-front/2,a.rise)],ink,.35,False,ink)
    b(X(130),Z(45),70,21.5,'#B7DCD7',teal,.35)
    t(X(200),Z(21),'Платы до 45 мм',3.9,teal,'B')
    for x,y,lab in [(22,FRONT,'80'),(211,BACK,'135')]:
        edge=X(0 if x<30 else D)
        for h in (0,y):v([(edge,Z(h)),(x,Z(h))],muted,.2)
        dimension(p,x,Z(y),x,oy,lab)
    for x in [0,D]:
        v([(X(x),Z(0)),(X(x),133)],muted,.2)
        v([side(x,1),side(x,23)],muted,.2)
    dimension(p,ox,131,X(D),131,'300')
    dimension(p,*side(0,20),*side(L,20),'305')
    t(113,88,'10,39°',4.5,teal,'B')
    v([(X(0),Z(80)),(X(170),Z(80))],muted,.28,[1.3,1.3])
    t(X(50),Z(14),'S2–S4',3.7,muted,'B')
    key(p,230,33,'02    Задняя стенка снаружи    /    1 : 3')
    rx,ry=241,50
    b(rx,ry,W/3,BACK/3,'#F1F5F6',ink,.4)
    for code,x,z,w,h,d in ports:
        cx,cy=rx+(W-x)/3,ry+(BACK-z)/3
        b(cx-w/6,cy-h/6,w/3,h/3,'#FFEDDE',rust,.43,0,[1.6,.85])
        t(cx,cy-h/6-3,code,4.35,rust,'B')
        t(cx,cy+1.2,'+',4,ink,'B')
        t(cx,ry+41,'USB • CSV' if code=='USB' else '5 В  /  3 А',3.4,muted,'B')
    dimension(p,rx,45,rx+W/3,45,'460')
    rows(p,230,105,['Резерв под кабельные вводы. Оси на высоте 52 от низа корпуса.',
                     'От левого края при взгляде сзади до USB — 66, до J10 — 400.',
                     'USB от ST-LINK через удлинитель, место 38 × 26, глубина 48.',
                     'J10 с ключом, место 36 × 30, глубина 25. Оба выреза уточнить.'])
    p.path([(15,141),(405,141)],line,.35)
    key(p,16,152,'03    На дне, вид сверху    /    1 : 2,5')
    bx,by,k=18,158,.4
    b(bx,by,460*k,300*k,paper,navy,.6)
    for name,x,y,w,d,h in blocks:
        cx,cy=bx+x*k,by+(D-y-d)*k
        b(cx,cy,w*k,d*k,'#DCEDE9' if name=='Power' else '#DAE7EE',teal if name=='Power' else muted,.43,1.2)
        t(cx+w*k/2,cy+d*k/2-1.8,{'Power':'Питание E1 и E2','ADC':'Измерители','STM32':'NUCLEO'}[name],4.3,navy,'B')
        t(cx+w*k/2,cy+d*k/2+5,f'{w} × {d} × {h}',3.65,ink)
    for code,x,z,w,h,d in ports:
        b(bx+(x-w/2)*k,by+.8,w*k,d*k,'#FFEDDE',rust,.35,0,[1.6,.85])
        t(bx+x*k,by+2+d*k/2,code,3.3,rust,'B')
    t(110,239,'Свободная зона под переключатели, выводы и жгуты',4.1,muted,'B')
    t(110,272,'ПЕРЕДНЯЯ СТЕНКА',3.8,teal,'B')
    v([(bx+5,by+101),(bx+5,by+115),(bx+19,by+115)],teal,.45)
    t(bx+7,by+105,'Y',3.5,teal,'B','start')
    t(bx+20,by+116,'X',3.5,teal,'B','start')
    key(p,219,152,'04    Принятые размеры и ограничения')
    for i,(label,lines) in enumerate([
        ('Панель и основание',['Панель 460 × 305 × 1,5 из алюминия. Дно и стенки толщиной 2.',
                              'Две поперечины 428 × 12 × 12 под панелью на Y = 77 и 214.',
                              'Восемь опор M3. Крепление опор уточнить на образце.']),
        ('Резервы под электронику',['Координаты дна от левого переднего угла, Y к задней стенке.',
                                    'Левые передние углы зон питания, АЦП и STM32 расположены',
                                    'в точках (24, 130), (215, 130), (350, 130). Высоты указаны от низа.']),
        ('Габаритные ограничения',['С тыльной стороны панели оставить под S2–S4 глубину 60,',
                                    'под регуляторы 51, под гнёзда 40 и под индикаторы 30.',
                                    'Положение плат, прорези вентиляции и трассы жгутов уточнить.'])]):
        yy=166+38*i
        t(219,yy,label,4.2,teal,'B','start')
        rows(p,219,yy+8,lines,6.5,3.9)
    foot(p,290,'Габариты оболочки приведены без ножек, головок винтов, ручек, вставок и проводов.','Корпус    460 × 300 × 80 … 135 мм')

def cuts(p,labels=True):
    p.rect(0,0,W,L,None,navy,.4)
    for a in items:
        x,y=a.x,a.y
        if a.kind=='oled':
            p.rect(x-14,y-8,28,16,None,ink,.35,1.5)
        else:p.dot(x,y,a.cut/2,None,ink,.35)
        size=5.5 if a.kind!='screw' else 3.5
        p.path([(x-size,y),(x+size,y)],muted,.2)
        p.path([(x,y-size),(x,y+size)],muted,.2)
        if labels:
            yy=y+(-10 if a.ref in ('X19','X2','X10') else 15 if a.kind=='oled' else -6 if y>288 else 10 if a.kind=='screw' else 12)
            p.text(x,yy,a.ref,5.3 if a.kind!='screw' else 4.6,navy,'B')

def coordinate(c):
    p=head(c,3,'Координаты лицевой панели','РАЗМЕТКА   •   мм')
    key(p,15,33,'01    Разметка со стороны оператора    /    1 : 2')
    cuts(Pen(c,27,50,.5))
    dimension(p,27,44,257,44,'460')
    for x in (27,257):p.path([(x,49),(x,42)],muted,.26)
    dimension(p,22,50,22,202.5,'305')
    for y in (50,202.5):p.path([(21,y),(26,y)],muted,.26)
    key(p,15,217,'02    Размеры вырезов для пробной посадки')
    for i,(name,desc) in enumerate([('DS1–DS4','4 окна 28 × 16, углы R1,5. Привязка по центру видимой области.'),
                                     ('X1–X3, X10–X20','14 отверстий Ø8,1 под изолированные гнёзда 4 мм.'),
                                     ('RV102, RV202','2 отв. Ø10,44 ±0,07. Сзади по кольцу Ø24 × 1,5, внутри Ø10,44. Ручки Ø34.'),
                                     ('S1, S2–S4','2 отверстия Ø6,5. Ручки Ø26, шаг положений 30°.'),
                                     ('SW101, SW201','2 отверстия Ø6,5 под тумблеры с резьбовой втулкой.'),
                                     ('H1–H8','8 отверстий Ø3,4 под винты M3. Центры H1–H3 на Y = 12.')]):
        p.text(15,228+9*i,name,4.05,teal,'B','start')
        p.text(58,228+9*i,desc,3.95,ink,'R','start')
    key(p,274,33,'03    Центры от левого верхнего угла')
    p.rect(274,39,131,8,navy)
    for x,label in [(277,'Позиция'),(316,'X'),(340,'Y'),(348,'Назначение')]:
        p.text(x,44.6,label,3.65,white,'B','end' if x in (316,340) else 'start')
    for i,a in enumerate(items):
        y=47+7.1*i
        group=i in (0,4,8,10,13,24)
        if i%2==0:p.rect(274,y,131,7.1,'#EFF4F5')
        if group:p.path([(274,y),(405,y)],line,.25)
        for x,s in [(277,a.ref),(316,str(a.x)),(340,str(a.y).replace('.',',')),(348,a.title)]:
            p.text(x,y+4.96,s,3.65,navy if x!=277 else teal,'B' if x==277 else 'R','end' if x in (316,340) else 'start')
    foot(p,290,'X вправо, Y вниз вдоль панели. База DXF слева внизу, Y в DXF равен 305 минус Y по таблице.','Перед обработкой проверить посадки.')

def master(c):
    p=head(c,4,'Шаблон для примерки','А2    •    1 : 1    •    мм',True)
    cuts(Pen(c,67,55))
    dimension(p,67,47,527,47,'460')
    dimension(p,57,55,57,360,'305')
    for x in (67,527):p.path([(x,45),(x,54)],muted,.23)
    for y in (55,360):p.path([(55,y),(66,y)],muted,.23)
    p.text(67,377,'Линия контроля 100 мм',4.5,teal,'B','start')
    p.path([(67,382),(67,386),(167,386),(167,382)],navy,.34)
    key(p,208,377,'Печатать в масштабе 100 % без подгонки. Сверить обе стороны и контрольный отрезок.')
    rows(p,208,386,['Шаг X10–X11 и X2–X3 равен 38 мм. Для JP1, R1 и JP2 шаг равен 19 мм.'])
    foot(p,410,'Для домашних принтеров тот же шаблон разбит на четыре листа А4.','Только для примерки',594)
def tile(c,i):
    c.setPageSize((297*mm,210*mm))
    tag=('Левый верх','Правый верх','Левый низ','Правый низ')[i]
    c.bookmarkPage('tile'+str(i))
    c.addOutlineEntry('А4   /   '+tag,'tile'+str(i))
    p=Pen(c)
    x,y=(220 if i%2 else 0),(142.5 if i>=2 else 0)
    ox,oy=28.5,23.75
    p.text(14,13,f'А4    /    {i+1} из 4     •     '+tag,4.65,navy,'B','start')
    p.text(283,13,'Стенд 09     /     100 %     /     Нахлёст 20 мм',4.1,teal,'B','end')
    c.saveState()
    path=c.beginPath()
    path.rect((ox-.4)*mm,(oy-.4)*mm,240.8*mm,163.3*mm)
    c.clipPath(path,stroke=0,fill=0)
    local=Pen(c,ox-x,oy-y)
    cuts(local)
    for xx,yy in [(230,32),(230,152.5),(230,274),(64,152.5),(396,152.5)]:
        local.dot(xx,yy,3,None,teal,.27)
        local.path([(xx-5,yy),(xx+5,yy)],teal,.25)
        local.path([(xx,yy-5),(xx,yy+5)],teal,.25)
    c.restoreState()
    p.text(14,198,'Совместите зелёные метки соседних листов. Проверьте отрезок 100 мм.',3.75,muted,'R','start')
    p.path([(178,194),(178,197),(278,197),(278,194)],navy,.32)

def pdf():
    out=OUT/'output'/'pdf'
    out.mkdir(exist_ok=True,parents=True)
    c=canvas.Canvas(str(out/'Panel.pdf'),invariant=1)
    c.setTitle('Стенд 09 • Корпус и лицевая панель')
    c.setAuthor('РЭС')
    p=head(c,1,'Лицевая панель','ОБЩИЙ ВИД   •   4 : 5')
    panel(Pen(c,26,29,.8))
    foot(p,290,'Показан режим № 2. Оба выхода отключены. Показания OLED условны. Размер панели 460 × 305 мм.','Макет для проверки компоновки')
    c.showPage()
    for draw in (case,coordinate,master):
        draw(c)
        c.showPage()
    for i in range(4):
        tile(c,i)
        c.showPage()
    c.save()
    from io import BytesIO
    for active,file in [(True,'Panel.svg'),(False,'Print.svg')]:
        stream=BytesIO()
        preview=canvas.Canvas(stream,pagesize=(W*mm,L*mm),invariant=1)
        p=Pen(preview)
        panel(p,active)
        p.svgout(file)
        preview.save()
        if active:
            import pymupdf
            with pymupdf.open(stream=stream.getvalue(),filetype='pdf') as pdfdoc:
                pdfdoc[0].get_pixmap(dpi=132).save(str(OUT/'Panel.png'))

def export():
    doc=ezdxf.new('R2010',units=4)
    model=doc.modelspace()
    for name,color in [('OUTLINE',7),('HOLES',1),('WINDOWS',3)]:
        doc.layers.add(name,color=color)
    model.add_lwpolyline([(0,0),(W,0),(W,L),(0,L)],close=True,dxfattribs={'layer':'OUTLINE'})
    with (OUT/'Panel.csv').open('w',newline='',encoding='utf-8-sig') as f:
        write=csv.writer(f,delimiter=';').writerow
        write(['Позиция','Назначение','X слева, мм','Y сверху, мм','Y в DXF, мм','Вырез, мм','Зона сзади, Ш × Д, мм','Глубина от лица, мм','Выступ, мм'])
        for a in items:
            x,y=a.x,L-a.y
            if a.kind=='oled':
                # Четверти окружности через bulge, единый замкнутый контур.
                b=2**.5-1
                points=[(-12.5,-8,0),(12.5,-8,b),(14,-6.5,0),(14,6.5,b),
                        (12.5,8,0),(-12.5,8,b),(-14,6.5,0),(-14,-6.5,b)]
                model.add_lwpolyline([(x+u,y+v,g) for u,v,g in points],format='xyb',close=True,dxfattribs={'layer':'WINDOWS'})
                cut='28 × 16 R1,5'
            else:
                model.add_circle((x,y),a.cut/2,dxfattribs={'layer':'HOLES'})
                cut='Ø'+str(a.cut).replace('.',',')
            write([a.ref,a.title,a.x,str(a.y).replace('.',','),f'{y:g}'.replace('.',','),cut,
                   f'{a.keep_w} × {a.keep_h}',a.depth,a.rise])
    from ezdxf import zoom
    zoom.extents(model)
    doc.saveas(OUT/'Panel.dxf')

def overview():
    """Аксонометрия из геометрии корпуса и графики панели, без внешних растров."""
    from io import BytesIO
    import pymupdf
    buff=BytesIO()
    w,h=588,436
    c=canvas.Canvas(buff,pagesize=(w*mm,h*mm))
    p=Pen(c)
    a,b=radians(17),radians(46)
    def view(x,y,z):
        return (30+x*cos(a)+y*sin(a),314+x*sin(a)*sin(b)-y*cos(a)*sin(b)-z*cos(b))
    def face(points,col,edge=None,width=.3):
        p.path([view(*v) for v in points],edge,width,False,col)
    p.rect(0,0,w,h,'#E5EBED')
    for d,col in [(14,'#DFE5E7'),(10,'#D9E0E3'),(7,'#D2DCDE'),(4,'#C7D1D6')]:
        face([(-d+4,-d,0),(W+d+4,-d,0),(W+d+4,D+d,0),(-d+4,D+d,0)],col)
    face([(0,0,0),(W,0,0),(W,0,FRONT),(0,0,FRONT)],'#456071',navy)
    face([(W,0,0),(W,D,0),(W,D,BACK),(W,0,FRONT)],'#233C4B',navy)
    for lift in [0,2.8]:
        p.path([view(0,0,FRONT-lift),view(W,0,FRONT-lift),view(W,D,BACK-lift)],'#0A1C27',.75)
    p.path([view(0,0,4),view(W,0,4),view(W,D,4)],'#213C4A',1.1)
    p.path([view(0,0,FRONT-4),view(W,0,FRONT-4)],'#617D8C',.75)
    p.path([view(W,0,0),view(W,0,FRONT)],'#132C3C',.54)
    class Surface(Pen):
        def xy(self,x,y):
            return x*mm,-y*mm
    front=Surface(c)
    def plane(z):
        e,f=view(0,D-z*SIN,BACK+z*COS)
        c.saveState()
        c.transform(cos(a),-sin(a)*sin(b),COS*sin(a),COS*cos(a)*sin(b)+SIN*cos(b),e*mm,(h-f)*mm)
    plane(0)
    panel(front)
    c.restoreState()
    for obj in sorted(items,key=lambda item:item.y):
        x,y=obj.x,obj.y
        if obj.kind in ('screw','oled'):continue
        if obj.kind=='jack':
            r=5
            color={1:teal,2:red,3:black,10:blue,11:red,12:red,13:red,14:red,15:blue,16:blue}.get(int(obj.ref[1:]),black)
        else:
            r=17 if obj.kind=='pot' else (2.65 if obj.kind=='switch' else 13)
            color='#263743'
        for i in range(1,obj.rise*2+1):
            z=i/2
            plane(z)
            if obj.kind=='switch':
                front.dot(x,y+6,r,'#B7C4CD' if z<12 else navy)
            else:
                front.dot(x,y,r,color if z>2 else black)
                if obj.kind!='jack' and z>3:
                    for q in range(0,360,8):
                        front.dot(*ray(x,y,r-.25,q),.33,'#52636B')
            c.restoreState()
        plane(obj.rise)
        if obj.kind=='jack':jack(front,x,y,color)
        elif obj.kind=='switch':front.dot(x,y+6,2.65,navy,line,.4)
        else:knob(front,x,y,r,{'pot':-133,'pol':-15,'mode':0}[obj.kind],mint if obj.ref=='RV102' else yellow if obj.ref=='RV202' else white)
        c.restoreState()
    c.save()
    with pymupdf.open(stream=buff.getvalue(),filetype='pdf') as pic:
        pic[0].get_pixmap(dpi=72).save(str(OUT/'Stand.png'))

if __name__=='__main__':
    export()
    pdf()
    overview()



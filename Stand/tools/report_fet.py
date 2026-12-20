"""Печать векторных графиков и таблиц. Требуются ReportLab и pypdf."""
from pathlib import Path
from io import BytesIO
from math import ceil
import os
import shutil
import subprocess
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from pypdf import PdfWriter
from fet import ROOT,OUT,NAMES,TYPES,tables,parameters

W,H=A4
ink='#13324A'
teal='#007369'
blue='#215CBA'
orange='#B64A13'
dim='#435F72'
grid='#D4E1E9'
pale='#F0F5F8'
colors=[teal,blue,orange]
for face,file in [('A','arial.ttf'),('B','arialbd.ttf')]:
    pdfmetrics.registerFont(TTFont(face,str(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/file)))

def n(x,d=3):
    if x is None:return '—'
    if abs(x)<.5*10**(-d):x=0
    return f'{x:.{d}f}'.rstrip('0').rstrip('.').replace('.',',').replace('-','−')

def txt(x,y,s,size=10,col=ink,b=False,align='left',width=None):
    face='B' if b else 'A'
    if width and pdfmetrics.stringWidth(s,face,size)>width:
        raise ValueError(f'Строка не помещается ({width} пт) {s}')
    c.setFont(face,size)
    c.setFillColor(col)
    {'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align](x,H-y,s)

def box(x,y,w,h,color):
    c.setFillColor(color)
    c.rect(x,H-y-h,w,h,stroke=0,fill=1)

def line(x,y,x2,y2,col=grid,w=.65):
    c.setStrokeColor(col)
    c.setLineWidth(w)
    c.line(x,H-y,x2,H-y2)

def page(num,heading):
    txt(36,34,'ЭЛЕКТРОНИКА     /     ЛАБОРАТОРНАЯ РАБОТА 2',9,teal,True)
    txt(W-36,34,'KiCad    /    ngspice    /    25 °C',9,dim,False,'right')
    line(36,44,W-36,44,ink,1.4)
    txt(36,75,heading,19,ink,True,width=W-72)
    line(36,799,W-36,799)
    txt(36,817,'Стенд 04     /     Вставка A4     •     Учебные модели без калибровки по экземплярам',9,dim)
    txt(W-36,817,f'{num}    /    6',9,ink,True,'right')

def chart(x,y,w,h,series,xticks,top,xlabel,steps=4,small=False):
    a,b=xticks[0],xticks[-1]
    def pos(t,z):return x+w*(t-a)/(b-a),y+h*(1-z/top)
    for t in xticks:
        X=pos(t,0)[0]
        line(X,y,X,y+h)
        txt(X,y+h+12,n(t,2),8,dim,False,'center')
    for j in range(steps+1):
        z=top*j/steps
        Y=pos(a,z)[1]
        line(x,Y,x+w,Y)
        txt(x-6,Y+2.6,n(z,3),8,dim,False,'right')
    txt(x+w,y+h+25,xlabel,8.5,dim,False,'right')
    if not small:txt(x-4,y-8,'Iс, мА',8.5,dim,True,'right')
    for pts,col in series:
        path=c.beginPath()
        for i,(u,v,mark) in enumerate(pts):
            X,Y=pos(u,v)
            (path.lineTo if i else path.moveTo)(X,H-Y)
        c.setStrokeColor(col)
        c.setLineWidth(1.55)
        c.drawPath(path,stroke=1,fill=0)
        c.setFillColor('#FFFFFF')
        c.setLineWidth(1.3)
        for u,v,mark in pts:
            if mark:
                X,Y=pos(u,v)
                c.circle(X,H-Y,2.25,stroke=1,fill=1)

def legend(x,y,strings):
    for col,t in zip(colors,strings):
        line(x,y-3,x+11,y-3,col,1.9)
        txt(x+15,y,t,8.6,col,True)
        x+=pdfmetrics.stringWidth(t,'B',8.6)+27

def overview(studies):
    page(1,'Статические характеристики полевых транзисторов')
    txt(36,97,'Цель работы — сравнить управление током стока у трёх n-канальных транзисторов с общим истоком.',10,dim)
    txt(36,113,'Слева показаны передаточные характеристики, справа — выходные. Кружками отмечены точки таблиц.',10,dim)
    for s in studies:
        y=137+(s.f-1)*213
        box(36,y-9,3,14,teal)
        txt(45,y+2,NAMES[s.f],13,ink,True)
        txt(111,y+2,TYPES[s.f],10,dim)
        txt(559,y+2,f'Таблицы 2.{s.table} и 2.{s.table+1}',9,dim,False,'right')
        legend(91,y+25,['E2 = 5 В','E2 = 10 В'])
        legend(356,y+25,['Uзи = '+n(s.fixed[0],3)+' В']+[n(g,3)+' В' for g in s.fixed[1:]])
        for out in (False,True):
            curves=s.output if out else s.transfer
            dots=s.o if out else s.t
            series=[([(p.ud if out else p.ug,p.i,p in dot) for p in group],col)
                    for group,dot,col in zip(curves,dots,colors)]
            peak=([6,4,10] if out else [6,10,10])[s.f-1]
            ticks=[0,2,4,6,8,10] if out else [[-2.5,-2,-1.5,-1,-.5,0],[-2,-1,0,1,2],[1.95,2.05,2.15,2.25,2.35,2.4]][s.f-1]
            chart(340 if out else 68,y+44,211,119,series,ticks,peak,'Uси, В' if out else 'Uзи, В',5 if peak==10 else 4)
        if s.f<3:line(36,y+198,559,y+198)
    txt(36,781,'По горизонтали отложены напряжения на выводах транзистора. E2 обозначает уставку источника.',9.4,dim)
    c.showPage()

def table(top,title,rows):
    txt(36,top-12,title,12,ink,True)
    dy=21
    dx=(W-72-131)/(len(rows[0])-1)
    for k,row in enumerate(rows):
        y=top+k*dy
        box(36,y,W-72,dy,ink if k==0 else pale if k%2 else '#FFFFFF')
        col='#FFFFFF' if k==0 else teal if row[0].startswith(('y','G')) else ink
        txt(43,y+14,row[0].replace('= -','= −'),9.2,col,k==0,width=123)
        for i,v in enumerate(row[1:]):
            t=n(v,5 if k==0 else 4)
            txt(167+dx*(i+.5),y+14,t,9.1,col,k==0,'center',width=dx-2)
    line(36,top+len(rows)*dy,W-36,top+len(rows)*dy)

def detail(s):
    f=s.f
    page(1+f,NAMES[f]+'    /    '+TYPES[f].lower())
    line1={1:'S1 в положении «минус». При нулевом смещении канал открыт.',
           2:'S1 задаёт отрицательное смещение для обеднения канала и положительное для обогащения.',
           3:'S1 в положении «плюс». Ток появляется при положительном смещении затвора.'}[f]
    txt(36,97,line1,10,dim,width=522)
    bound=('Начало проводимости' if f==3 else 'Отсечка')+' при E2 = 10 В'
    txt(36,119,bound+'      Uзи ≈ '+n(s.threshold,4)+' В',11,teal,True)
    txt(36,136,'Граница определена по смене нулевого кода A1 на первый ненулевой. Шаг поиска по уставке E1 равен 1 мкВ.',9.2,dim,width=523)
    t,o=tables(s)
    table(178,f'Таблица 2.{s.table}     /     Передаточные характеристики',t)
    txt(36,279,'y21 = ΔIс / ΔUзи при E2 = 10 В. Каждую разность вычисляем от указанной точки до следующей справа.',9.3,dim,width=523)
    table(322,f'Таблица 2.{s.table+1}     /     Выходные характеристики',o)
    ref=n(s.fixed[s.ref],5)
    txt(36,487,'Uси, Gвых и y22 приведены при Uзи = '+ref+' В. Падение напряжения на A1 и контакте SA1 учтено.',9.3,dim,width=523)
    txt(36,503,'Gвых = Iс / Uси при E2 > 0. Для y22 = ΔIс / ΔUси берём две соседние точки. Прочерк означает отсутствие расчёта.',9.3,dim,width=523)
    line(36,519,559,519)
    y21,gout,y22=parameters(s)
    for j,(label,values,col) in enumerate(zip(['Крутизна y21','Проводимость Gвых','Проводимость y22'],[y21,gout,y22],colors)):
        x=36+178*j
        txt(x,542,label+', мСм',10,col,True)
        group=s.o[s.ref] if j else s.t[1]
        pts=[(p.ud if j else p.ug,v,True) for p,v in zip(group,values) if v is not None]
        ticks=[0,2,4,6,8,10] if j else [[-2,-1.5,-1,-.5,0],[-1.5,-.5,.5,1.5],[2,2.1,2.2,2.3,2.4]][f-1]
        peak=[[5,4,4],[5,2,2],[50,20,20]][f-1][j]
        chart(x+25,559,133,98,[(pts,col)],ticks,peak,'Uси, В' if j else 'Uзи, В',5 if peak in (5,50) else 4,True)
    box(36,704,523,78,pale)
    txt(48,722,'Что показывает модель',10.6,ink,True)
    lines={
        1:[f'При E2 = 10 В изменение Uзи от {n(s.gates[0])} до 0 В повышает ток с {n(s.t[1][0].i)} до {n(s.t[1][-1].i)} мА.',
           'Отрицательное смещение затвора сужает канал. При Uзи = 0 В рост тока замедляется после выхода',
           f'на насыщение. На последнем интервале от 8 до 10 В значение y22 составляет {n(y22[-2],4)} мСм.'],
        2:[f'При Uзи = 0 В и E2 = 10 В ток равен {n(s.t[1][3].i)} мА. При смене знака Uзи с −{n(s.fixed[-1])} до +{n(s.fixed[-1])} В',
           f'он увеличивается с {n(s.o[0][-1].i)} до {n(s.o[-1][-1].i)} мА. Канал проводит при нулевом смещении.',
           f'Крутизна возрастает от {n(y21[0])} до {n(y21[-2])} мСм. Это соответствует обогащению канала.'],
        3:[f'При Uзи = 0 В A1 показывает ноль. Верхняя рабочая уставка Uзи равна {n(s.maximum,6)} В при E2 = 10 В.',
           f'На стоке {n(s.o[1][-1].ud,5)} В, ток {n(s.o[1][-1].i,4)} мА. Из 10 мА около 8,5 мкА потребляет V2, ещё 0,5 мкА',
           'оставлено в запасе. При дальнейшем увеличении E1 срабатывает ограничение тока E2.']
    }[f]
    for j,t in enumerate(lines):txt(48,740+15*j,t,9.6,dim,width=499)
    c.showPage()

def report(studies):
    global c
    buf=BytesIO()
    c=Canvas(buf,pagesize=A4)
    overview(studies)
    for s in studies:detail(s)
    c.save()
    doc=PdfWriter()
    doc.append(buf)
    doc.append(str(ROOT/'Stand.pdf'),import_outline=False)
    doc.append(str(ROOT/'FET'/'FET.pdf'),import_outline=False)
    doc.add_metadata({'/Title':'Работа 2. Исследование статических характеристик полевых транзисторов','/Author':'Электроника'})
    for k,t in enumerate(['Семейства характеристик',*NAMES.values(),'Общая схема стенда','Вставка A4']):
        doc.add_outline_item(t,k)
    pdf=OUT/'Lab02.pdf'
    doc.write(str(pdf))
    if shutil.which('pdftoppm'):
        subprocess.run(['pdftoppm','-png','-r','165','-singlefile',str(pdf),str(OUT/'FET')],check=True)


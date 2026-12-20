"""Векторный отчёт по данным ngspice. Нужны ReportLab, pypdf и шрифты Arial."""
import os
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from pypdf import PdfWriter
from bjt import ROOT,OUT,TITLES,PINS,VT,SHORT

W,H=A4
ink='#102F49'
teal='#007369'
blue='#215CBA'
orange='#B64A13'
dim='#435F72'
grid='#D4E1E9'
pale='#F0F5F8'
warn='#FFF0E6'
colors={1:'#285AC0',2:'#007667',3:'#BF5316',4:'#85438D',5:'#172D44'}
reference='https://ic-info.ru/upload/iblock/ca5/198%D0%9D%D0%A21.pdf#page=1'
for face,file in [('A','arial.ttf'),('B','arialbd.ttf')]:
    pdfmetrics.registerFont(TTFont(face,str(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/file)))

def n(x,d=3,trim=True):
    if x is None:return '—'
    if abs(x)<.5*10**(-d):x=0
    s=f'{x:.{d}f}'
    if trim:s=s.rstrip('0').rstrip('.')
    return s.replace('.',',').replace('-','−')

def txt(x,y,s,size=10,col=ink,b=False,align='left',width=None):
    face='B' if b else 'A'
    length=pdfmetrics.stringWidth(s,face,size)
    if (width and length>width) or (align=='left' and x+length>W-25):
        raise ValueError(f'Строка не помещается ({length:.1f} пт) {s}')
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
    txt(36,34,'ЭЛЕКТРОНИКА     /     ЛАБОРАТОРНАЯ РАБОТА 5',9,teal,True)
    txt(W-36,34,'KiCad    /    ngspice    /    25 °C',9,dim,False,'right')
    line(36,44,W-36,44,ink,1.4)
    txt(36,75,heading,19,ink,True,width=W-72)
    line(36,799,W-36,799)
    txt(36,817,'Стенд 05     /     Вставка A5     •     Учебная модель без калибровки по экземплярам',9,dim)
    txt(W-36,817,f'{num}    /    8',9,ink,True,'right')

def chart(x,y,w,h,curves,xs,ys,unit,warning=False):
    a,b=xs[0],xs[-1]
    lo,hi=ys[0],ys[-1]
    def pos(t,z):return x+w*(t-a)/(b-a),y+h*(hi-z)/(hi-lo)
    if warning:
        end=pos(-5,0)[0] if a<-5<b else x+w
        box(x,y,end-x,h,warn)
    for t in xs:
        X=pos(t,0)[0]
        line(X,y,X,y+h,dim if t==0 else grid,.85 if t==0 else .6)
        txt(X,y+h+12,n(t,3),8,dim,False,'center')
    for z in ys:
        Y=pos(a,z)[1]
        line(x,Y,x+w,Y,dim if z==0 else grid,.85 if z==0 else .6)
        txt(x-6,Y+2.6,n(z,2),8,dim,False,'right')
    txt(x+w,y+h+25,'U, В',8.5,dim,False,'right')
    txt(x,y-8,unit,8.5,dim,True)
    for pts,col in curves:
        path=c.beginPath()
        visible=[(u,v,m) for u,v,m in pts if a<=u<=b and lo-1e-5<=v<=hi+1e-5]
        for j,(u,v,m) in enumerate(visible):
            X,Y=pos(u,v)
            (path.lineTo if j else path.moveTo)(X,H-Y)
        c.setStrokeColor(col)
        c.setLineWidth(1.45)
        c.drawPath(path,stroke=1,fill=0)
        c.setFillColor('#FFFFFF')
        c.setLineWidth(1.25)
        for u,v,mark in visible:
            if mark:
                X,Y=pos(u,v)
                c.circle(X,H-Y,2.1,stroke=1,fill=1)

def iv(group,rows):
    return sorted([(p.u,p.i,False) for p in group]+[(p.u,p.i,True) for p in rows])

def resistance(rows):
    return sorted((p.u,p.R/1000,True) for p in rows if p.goal)

def overview(branches,tables):
    page(1,'Интегральные биполярные транзисторы')
    txt(36,97,'Диодное включение     /     Матрица КР198НТ1А',13,teal,True)
    txt(36,122,'Цель работы — исследовать ВАХ пяти схем включения n–p–n-транзисторов и сравнить их статические',10,dim)
    txt(36,136,'сопротивления. Во всех опытах использованы источник E2, резистор 1 кОм, шунт A2 и входной делитель V2.',10,dim)
    txt(36,167,'Прямые ветви в области проводимости',13,ink,True)
    txt(558,167,'Кружками отмечены точки таблиц',9,dim,False,'right')
    for k in TITLES:
        x=37+105*(k-1)
        line(x,186,x+13,186,colors[k],2)
        txt(x+17,189,f'5.{k}  '+SHORT[k],8.3,colors[k],True,width=88)
    chart(65,216,483,166,[(iv(branches[k],tables[k]),colors[k]) for k in TITLES],
          [.60,.65,.70,.75,.80,.85,.90],[0,2,4,6,8,10],'I, мА')
    txt(36,426,'Сравнение при прямом токе 6 мА',12,ink,True)
    txt(319,426,'Обратные ветви 5.2, 5.4 и 5.5',12,ink,True)
    for i,k in enumerate([0,*TITLES]):
        y=443+i*22
        box(36,y,256,22,ink if not i else pale if i%2 else '#FFFFFF')
        if not i:row=['Схема','XP2','U, В','R, Ом']
        else:
            p=tables[k][1]
            row=[f'5.{k}',PINS[k],n(p.u,4,False),n(p.R,2,False)]
        for x,t in zip([63,122,184,257],row):
            txt(x,y+15,t,9.7,'#FFFFFF' if not i else colors[k],True,'center')
    line(36,575,292,575)
    chart(348,463,198,103,[(iv(branches[k],tables[k]),orange) for k in [-2,-4,-5]],
          [-6.8,-6.75,-6.7,-6.65,-6.6,-6.55,-6.5],[-10,-8,-6,-4,-2,0],'I, мА',True)
    txt(36,604,'Выводы',10,ink,True)
    txt(89,604,'При 6 мА падение напряжения минимально в схеме 5.5 и максимально в схеме 5.3.',10,dim)
    txt(36,619,'При E2 = 5 В на обратной ветви A2 показывает ноль. В области пробоя три ВАХ совпадают в масштабе',10,dim)
    txt(36,633,'графика, поскольку параметры модели перехода эмиттер–база одинаковы у всех транзисторов.',10,dim)
    box(36,644,523,101,warn)
    txt(48,664,'Обратный пробой рассчитан только для симулятора',11,orange,True)
    txt(48,683,'Для ветви эмиттер–база принято условное BV = 6,6 В. Все 12 ненулевых точек обратных таблиц',9.8,ink)
    txt(48,698,'превышают справочные 5 В. При −6 мА и около −10 мА также превышены 20 мВт на транзистор.',9.8,ink)
    txt(48,713,'Не воспроизводить эти режимы на реальной микросхеме. Температурная деградация не моделировалась.',9.8,ink)
    txt(48,733,'Справочные данные КР198НТ1А, с. 1  (ссылка)',9,blue,True)
    c.linkURL(reference,(48,H-739,250,H-720),relative=0)
    txt(36,765,'ПГУТИ, «Электроника», часть 2, с. 57–70. Таблицы 5.1–5.5 и графики приведены на с. 2–6.',9.6,dim)
    txt(36,781,f'В расчёте {sum(map(len,branches.values()))} точек ВАХ и 45 строк таблиц. На с. 7–8 приведены схемы стенда и вставки.',9.6,dim)
    c.showPage()

def detail(k,branches,tables):
    rev=-k in branches
    page(k+1,f'5.{k}     /     {TITLES[k]}')
    xp={1:'База и эмиттер → XP1. Коллектор → XP2.',
        2:'База → XP1. Эмиттер → XP2. Вывод 4 свободен.',
        3:'База → XP1. Коллектор → XP2. Вывод 5 свободен.',
        4:'База → XP1. Эмиттер и коллектор → XP2.',
        5:'База и коллектор → XP1. Эмиттер → XP2.'}
    txt(36,98,f'VT{VT[k]}     /     XP2 → {PINS[k]}',11,teal,True)
    txt(184,98,xp[k],10,dim)
    txt(36,117,'Прямо     XP1 → X11,  XP3 → X10',9.7,dim)
    txt(280,117,'Обратно     XP1 → X10,  XP3 → X11' if rev else 'Измеряется только прямая ветвь',9.7,dim)
    txt(36,145,f'Таблица 5.{k}     /     Расчётные значения',12,ink,True)
    txt(559,145,'R = U / I      •      P = U · I',9.6,dim,False,'right')
    rows=tables[k]+tables.get(-k,[])
    dy=17.8 if rev else 23
    for j,p in enumerate([None,*rows]):
        y=156+j*dy
        box(36,y,523,dy,ink if not p else warn if p.flags else pale if j%2 else '#FFFFFF')
        if not p:row=['Ветвь','Задано, мА','I, мА','U, В','R, Ом','P, мВт','Пределы']
        else:
            row=['Обратная' if p.dut<0 else 'Прямая',n(p.goal),n(p.i,5),n(p.u,5,False),n(p.R,2,False),
                 n(p.power,2,False),'U и P' if p.power>20 else 'U' if p.flags else '—']
        for idx,(x,t) in enumerate(zip([73,149,221,294,369,444,522],row)):
            col='#FFFFFF' if not p else orange if p.flags and idx in (0,6) else ink
            txt(x,y+dy/2+3.1,t,9.3,col,not p or idx==0,'center')
        if j==6 and rev:line(36,y+dy,559,y+dy,orange,.85)
    end=156+(len(rows)+1)*dy
    line(36,end,559,end)
    if rev:
        txt(36,end+15,'U — превышены 5 В на переходе Э–Б. P — превышены 20 мВт. Оранжевым выделены расчёты за пределами.',9.2,orange)
    else:
        txt(36,end+15,'Показаны напряжение на выводах DA1 и ток A2 до квантования. Сопротивление при нулевом токе не определено.',9.15,dim)
    dy1=445 if rev else 401
    h=95 if rev else 134
    txt(36,dy1-33,'Вольт-амперная характеристика',11.3,ink,True)
    txt(307,dy1-33,'Прямая ветвь крупно',11.3,ink,True)
    if rev:
        chart(65,dy1,209,h,[(iv(branches[-k],tables[-k]),orange),(iv(branches[k],tables[k]),teal)],
              [-7,-5,-3,-1,0,1],[-10,-5,0,5,10],'I, мА',True)
    else:
        chart(65,dy1,209,h,[(iv(branches[k],tables[k]),teal)],[0,.2,.4,.6,.8,.9],[0,2,4,6,8,10],'I, мА')
    chart(341,dy1,208,h,[(iv(branches[k],tables[k]),teal)],[.6,.65,.7,.75,.8,.85,.9],[0,2,4,6,8,10],'I, мА')
    txt(36,590,'Прямое сопротивление',11.3,ink,True)
    chart(65,620,209 if rev else 484,89,[(resistance(tables[k]),blue)],
          [.6,.65,.7,.75,.8,.85,.9],[0,.3,.6,.9,1.2,1.5],'Rпр, кОм')
    if rev:
        txt(307,590,'Обратное сопротивление',11.3,ink,True)
        chart(341,620,208,89,[(resistance(tables[-k]),orange)],
              [-6.8,-6.75,-6.7,-6.65,-6.6,-6.55],[0,3,6,9,12,15],'Rобр, кОм',True)
    box(36,747,523,40,pale)
    txt(46,763,'При заданном модуле тока 10 мА срабатывает ограничитель E2. Для расчёта R взят фактический ток.',9.6,ink)
    txt(46,778,'При E2 = 0 В вход V2 смещает напряжение примерно на 0,5 мВ. В точке нулевого тока R пропущено.',9.6,dim)
    c.showPage()

def report(branches,tables):
    global c
    buf=BytesIO()
    c=Canvas(buf,pagesize=A4)
    overview(branches,tables)
    for k in TITLES:detail(k,branches,tables)
    c.save()
    doc=PdfWriter()
    doc.append(buf)
    doc.append(str(ROOT/'Stand.pdf'),import_outline=False)
    doc.append(str(ROOT/'BJT'/'BJT.pdf'),import_outline=False)
    doc.add_metadata({'/Title':'Работа 5. Исследование интегральных биполярных транзисторов в диодном включении','/Author':'Электроника'})
    labels=['Сравнение ВАХ']+[f'5.{k}  {v}' for k,v in TITLES.items()]+['Общая схема стенда','Вставка A5']
    for k,t in enumerate(labels):doc.add_outline_item(t,k)
    pdf=OUT/'Lab05.pdf'
    doc.write(str(pdf))
    if shutil.which('pdftoppm'):
        subprocess.run(['pdftoppm','-png','-r','165','-singlefile',str(pdf),str(OUT/'VAH')],check=True)


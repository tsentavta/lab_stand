"""Регуляторы рабочей точки для экспортированного списка соединений."""
import math
import sys
import tkinter as tk
from tkinter import ttk
import os
import tempfile
from pathlib import Path
from check import solve,variant,resistor,ROOT
from digital import Meters,Journal,encode,decode,CHANNELS
from iv import NAMES,curve
from plot_window import show
from fet import NAMES as FETS,study
from fet_window import show as show_fet
import bjt

navy='#163650'
teal='#007368'
dim='#48677c'
bg='#edf2f6'
white='white'
app=tk.Tk()
app.title('Электроника   /   Цифровые измерения')
app.configure(bg=bg)
smoke='--test' in sys.argv
if smoke:app.withdraw()
if smoke: temp=tempfile.TemporaryDirectory()
journal=Journal(Path(temp.name) if smoke else ROOT/'records',
                ('Вставка','Уставка E2, В','Предел E2, мА','U диода, В','I диода, мА'))
adc=Meters()
last=None
app.resizable(True,False)
app.columnconfigure(0,weight=1)
app.option_add('*Font',('Segoe UI',11))
lab=tk.IntVar(value=5)
sample_names={**NAMES,0:'R2 • проверка'}
fet_names={**FETS,0:'R3, R4 • проверка'}
matrix_names={**bjt.NAMES,0:sample_names[0]}
choices={1:sample_names,2:fet_names,5:matrix_names}
device=tk.StringVar(value=matrix_names[1])
def selected():
    return next(i for i,v in sample_names.items() if v==device.get()) if lab.get()==1 else 0
def transistor():
    return next(i for i,v in fet_names.items() if v==device.get()) if lab.get()==2 else 0
def matrix():
    return next(i for i,v in matrix_names.items() if v==device.get()) if lab.get()==5 else 0
pol=tk.IntVar(value=-1)
test=tk.BooleanVar(value=False)
u1,u2,i1,i2=[tk.DoubleVar(value=i) for i in [0,4,10,10]]
def row(parent,color=white):
    f=tk.Frame(parent,bg=color)
    f.pack(fill='x')
    return f
def title(f,t,size=11,fg=navy,bold=False,**kw):
    w=tk.Label(f,text=t,bg=f['bg'],fg=fg,font=('Segoe UI',size,'bold' if bold else 'normal'),anchor='w')
    w.pack(**kw)
    return w
def radio(f,t,var,val):
    def switch():
        # По методичке перед сменой работы или положения S1 источники обнуляются.
        u1.set(0)
        u2.set(0)
        if var is lab:device.set(choices[val][1])
        refresh()
    w=tk.Radiobutton(f,text=t,variable=var,value=val,fg=navy,bg=f['bg'],activebackground=f['bg'],
                     selectcolor=white,command=switch,highlightthickness=0)
    w.pack(side='left',padx=6)
    return w
def box(f):
    b=tk.Frame(f,bg=white,padx=19,pady=13)
    b.pack(side='left',expand=True,fill='both',padx=5)
    return b
def knob(f,t,val,lo,hi):
    label=title(f,t,10,dim,fill='x',pady=(9,0))
    scale=tk.Scale(f,variable=val,orient='horizontal',from_=lo,to=hi,resolution=.01,length=295,
                   sliderlength=19,width=9,bg=white,fg=teal,activebackground=teal,
                   troughcolor='#bdd5db',showvalue=False,highlightthickness=0,bd=1,command=queue)
    scale.pack(fill='x',pady=(3,5))
    return label,scale

def reading(f,t):
    b=tk.Frame(f,bg=navy,padx=14,pady=9)
    b.pack(side='left',expand=True,fill='both',padx=5)
    title(b,t,10,'#b4d6e0',True,fill='x')
    w=title(b,'—',17,'#87f6d5',True,fill='x')
    w.config(width=12,font=('Consolas',17,'bold'))
    scale=title(b,'',10,'#c6dce9',fill='x')
    return w,scale

def save_point():
    if last is None:return
    try:
        d=selected() or matrix()
        sign=-1 if selected()==4 or matrix()<0 else 1
        def num(x):return f'{x:.6f}'.replace('.',',')
        journal.append(encode(last),[device.get() if not test.get() else '200 Ом',
            num(u2.get()),num(i2.get()),num(sign*last.device) if d else '',
            num(sign*last.values[3]) if d else ''])
        record.config(text=f'{journal.count}  •  {journal.path.name}',fg=teal)
        if not smoke:open_dir.config(state='normal')
    except (OSError,ValueError) as exc:
        record.config(text=str(exc),fg='#a43111')

def set_point(value):
    u2.set(value)
    queue()

def set_current(target):
    # В таблицах 5.1–5.5 ограничитель E2 установлен на 10 мА.
    try:
        p=bjt.at_current(matrix(),target)
        i2.set(10)
        set_point(p.setting)
    except Exception as exc:
        record.config(text='Ошибка подбора тока. '+str(exc)[-65:],fg='#a43111')
        if smoke:raise

def set_fet_point(p):
    pol.set(-1 if p.g<0 or p.fet==1 else 1)
    u1.set(abs(p.g))
    u2.set(p.d)
    i2.set(10)
    refresh()

def graph():
    f=transistor()
    m=matrix()
    if not (selected() or f or m):return
    app.config(cursor='watch')
    plot.config(state='disabled',text='Расчёт…')
    app.update_idletasks()
    try:
        if f:return show_fet(app,study(f),set_fet_point)
        if m:
            bjt.connections()
            return show(app,bjt.curve(m,i2.get()),set_point,bjt.NAMES[m])
        return show(app,curve(selected(),i2.get()),set_point)
    except Exception as exc:
        record.config(text='Ошибка ВАХ. '+str(exc)[-75:],fg='#a43111')
        if smoke:raise
    finally:
        app.config(cursor='')
        plot.config(state='normal',text='Характеристики' if f else 'Снять ВАХ')

def update_values():
    global job,last
    job=None
    fet=lab.get()==2
    for (lbl,_),name,val,unit in zip(knobs,['Напряжение','Предел тока']*2,[u1,i1,u2,i2],['В','мА']*2):
        precision=6 if (val is u1 and fet) or (val is u2 and matrix()) else 2
        lbl.config(text=f'{name}     {val.get():.{precision}f} {unit}'.replace('.',','))
    fine.set(f'{u1.get():.6f}'.replace('.',','))
    d=selected()
    f=transistor()
    m=matrix()
    deck=variant(lab=lab.get(),dut=d,fet=f,bjt=abs(m),rev5=int(m<0),pol=pol.get(),u_e1=u1.get(),u_e2=u2.get(),
                 i_e1=f'{i1.get()}m',i_e2=f'{i2.get()}m')
    if test.get() and not (d or f or m):
        for r in (['R3','R4'] if fet else ['R2']):deck=resistor(deck,r,200)
    try:
        v=solve(deck)
        last=adc.sample(lab.get(),pol.get(),[v['x'+n.lower()+'.read'] for n in CHANNELS])
    except Exception as exc:
        last=None
        save.config(state='disabled')
        for w,s in meters:
            w.config(text='—')
            s.config(text='')
        for w in (mode1,mode2,detail):w.config(text='—')
        state.config(text='Ошибка расчёта.  '+str(exc)[-100:],fg='#a43111')
        if smoke: raise
        return
    def fmt(x,unit):
        if abs(x)<.0005:x=0
        return f'{x:.3f} {unit}'.replace('.',',')
    ug=v['/gate']-v['/source']
    e1=v['xv1.read']
    e2=v['/e2_p']-v['/e2_n']
    for i,((w,s),val,lim) in enumerate(zip(meters,last.values,last.ranges)):
        unit='В' if i<2 else 'мА'
        decimals=4 if lim==1 else 2 if lim==100 else 3
        if abs(val)<.5*10**(-decimals):val=0.
        w.config(text=f'{val:.{decimals}f} {unit}'.replace('.',','))
        s.config(text=f'АВТО    {lim} {unit}')
    detail.config(text=('Uзи   '+fmt(last.gate,'В')+'      /      Uси   ' if fet else 'U образца   ')+fmt(last.device,'В'))
    save.config(state='normal')
    for w,channel,actual,requested in [(mode1,'E1',e1,u1.get()),(mode2,'E2',e2,u2.get())]:
        limited=actual<requested-.0001
        status='Ограничение тока' if limited else 'Стабилизация напряжения'
        if channel=='E1' and not fet:status='Выход отключён от вставки'
        w.config(text=fmt(actual,'В')+'   ·   '+status,fg='#a54b12' if limited else teal)
    load=('R3 и R4 по 200 Ом' if test.get() else 'R3 = 1 МОм, R4 = 2 кОм') if fet else (
          'R1 = 1 кОм, R2 = 200 Ом' if test.get() else 'R1 = 1 кОм, R2 = 1,5 кОм')
    if m:
        sign=-1 if m<0 else 1
        u=sign*last.device
        i=sign*last.values[3]
        detail.config(text='U диода   '+fmt(u,'В')+'      /      I диода   '+fmt(i,'мА'))
        exact=bjt.voltage(v,m)
        outside=exact < -5 or abs(exact*v['xa2.read'])>20
        power=abs(exact*v['xa2.read'])
        label=f'A5   •   XP2 → {bjt.PINS[abs(m)]}   •   {power:.2f} мВт'.replace('.',',')
        if outside:label+='   •   За пределами микросхемы'
        state.config(text=label,fg='#ae350e' if outside else navy)
    elif d:
        sign=-1 if d==4 else 1
        detail.config(text='U диода   '+fmt(sign*last.device,'В')+'      /      I диода   '+fmt(sign*last.values[3],'мА'))
        state.config(text=NAMES[d]+'     •     R1 = 1 кОм',fg=navy)
    elif f:state.config(text=f'A4    •    SA1 = {f}    •    '+FETS[f],fg=navy)
    else:state.config(text='Нагрузка    '+load,fg=navy)
    return e1,ug,e2,v['xv2.read'],v['xa1.read']/1000,v['xa2.read']/1000

job=None
def queue(*args):
    global job,last
    last=None
    save.config(state='disabled')
    if job is not None: app.after_cancel(job)
    job=app.after(35,update_values)
def refresh():
    fet=lab.get()==2
    names=choices[lab.get()]
    if device.get() not in names.values():
        device.set(names[1])
        u1.set(0)
        u2.set(0)
    selector.config(values=list(names.values()),state='readonly')
    f=transistor()
    m=matrix()
    active=f or selected() or m
    for w in presets.winfo_children():w.destroy()
    if m:
        presets.pack(fill='x',before=buttons,pady=(0,8))
        title(presets,'Ток, мА',10,navy,True,side='left',padx=6)
        for value in (bjt.REVERSE if m<0 else bjt.DIRECT):
            ttk.Button(presets,text=str(value).replace('.',',').replace('-','−'),width=5,
                       command=lambda x=value:set_current(x)).pack(side='left',padx=2)
        note='Предел 10 мА. Пробой только в модели.' if m<0 else 'Точки таблицы при пределе E2 в 10 мА'
        title(presets,note,10,'#ae350e' if m<0 else dim,side='right',padx=6)
    else:presets.pack_forget()
    plot.config(state='normal' if active else 'disabled',text='Характеристики' if fet else 'Снять ВАХ')
    resistor_toggle.config(state='disabled' if active else 'normal')
    if active:test.set(False)
    if f in (1,3):pol.set(-1 if f==1 else 1)
    for w,sign in zip(polarity,(-1,1)):
        w.config(state='normal' if fet and (f in (0,2) or sign==pol.get()) else 'disabled')
    fine_box.config(state='normal' if fet else 'disabled')
    knobs[2][1].config(to=10 if fet else 25,resolution=.000001 if m else .01,digits=9 if m else 0)
    if fet and u2.get()>10:u2.set(10)
    queue()
def reset():
    adc.ranges=(1,1,1,1)
    device.set(bjt.NAMES[1])
    for var,x in zip([lab,pol,test,u1,u2,i1,i2],[5,-1,False,0,4,10,10]):var.set(x)
    refresh()

def enter_gate(event=None):
    try:
        value=float(fine.get().replace(',','.'))
        if not 0<=value<=10:raise ValueError
    except ValueError:
        state.config(text='Введите E1 от 0 до 10 В',fg='#a43111')
        return
    u1.set(round(value,6))
    queue()

head=tk.Frame(app,bg=navy,padx=24,pady=15)
head.grid(row=0,column=0,sticky='ew')
title(head,'Цифровые измерения',16,white,True,side='left')
title(head,'МОДЕЛЬ    /    KiCad    ·    ngspice',10,'#b8e4df',side='right')
main=tk.Frame(app,bg=bg,padx=13,pady=12)
main.grid(row=1,column=0,sticky='ew')
bar=row(main,bg)
for n in (1,2,5):radio(bar,'Работа '+str(n),lab,n)
selector=ttk.Combobox(bar,textvariable=device,values=list(matrix_names.values()),state='readonly',width=24)
selector.pack(side='left',padx=6)
selector.bind('<<ComboboxSelected>>',lambda ev:(u1.set(0),u2.set(0),refresh()))
plot=ttk.Button(bar,text='Снять ВАХ',command=graph)
plot.pack(side='left',padx=5)
ttk.Button(bar,text='Сброс',command=reset).pack(side='right',padx=6)
tk.Frame(main,bg=bg,height=10).pack()
channels=row(main,bg)
left,right=box(channels),box(channels)
title(left,'E1    Смещение затвора',13,navy,True,fill='x')
title(right,'E2    Питание нагрузки',13,navy,True,fill='x')
knobs=[]
for b,u,i in [(left,u1,i1),(right,u2,i2)]:
    knobs.extend([knob(b,'Напряжение',u,0,10),knob(b,'Предел тока',i,.01,10)])
knobs[0][1].config(resolution=.000001,digits=9,bigincrement=.01)
mode1=title(left,'',10,teal,True,fill='x',pady=6)
mode2=title(right,'',10,teal,True,fill='x',pady=6)
for mode in (mode1,mode2):mode.config(width=41)
signs=row(left)
title(signs,'S1',10,dim,True,side='left')
polarity=[radio(signs,t,pol,p) for p,t in [(-1,'Минус'),(1,'Плюс')]]
fine=tk.StringVar()
fine_box=ttk.Entry(signs,textvariable=fine,width=11)
fine_box.pack(side='right',padx=4)
fine_box.bind('<Return>',enter_gate)
title(signs,'E1, В ↵',10,dim,side='right')
resistor_toggle=tk.Checkbutton(right,text='Нагрузка 200 Ом',command=refresh,variable=test,bg=white,
               activebackground=white,fg=navy)
resistor_toggle.pack(anchor='w')
title(main,'Показания приборов',12,navy,True,anchor='w',padx=6,pady=(14,8))
f=row(main,bg)
meters=[reading(f,n) for n in ('V1    /    E1','V2    /    Вставка','A1    /    Сток','A2    /    Диод')]
values=row(main,bg)
detail=title(values,'',11,teal,True,side='left',padx=6,pady=10)
state=title(values,'',10,navy,False,side='right',padx=6)
buttons=row(main,bg)
presets=tk.Frame(main,bg=bg)
save=ttk.Button(buttons,text='Записать точку в CSV',command=save_point,state='disabled')
save.pack(side='left',padx=6)
record=title(buttons,'Данные модели',10,dim,side='left',padx=6)
open_dir=ttk.Button(buttons,text='Папка измерений',command=lambda:os.startfile(str(journal.folder)),state='disabled')
open_dir.pack(side='right',padx=6)
refresh()
if smoke:
    app.update_idletasks()
    for vals,want in [([2,-1,False,2,10,10,10],(2,-2,10,10,.0049987,0)),
                      ([2,1,True,5,10,3,4],(.6000,.6000,.802,.802,.004,0)),
                      ([1,-1,False,2,25,10,10],(2,0,24.98555,14.98552,0,.009987)),
                      ([5,-1,True,2,25,10,10],(2,0,12.00478,2.00474,0,.009999))]:
        device.set(fet_names[0] if vals[0]==2 else sample_names[0])
        for variable,x in zip([lab,pol,test,u1,u2,i1,i2],vals):
            if variable is u2:refresh()
            variable.set(x)
        refresh()
        app.after_cancel(job)
        got=update_values()
        assert all(math.isclose(x,y,abs_tol=1e-4) for x,y in zip(got,want)),got
        assert last==decode(encode(last))
        save.invoke()
    assert journal.count==4
    assert len(journal.path.read_text('utf-8-sig').splitlines())==5
    reset()
    lab.set(1)
    for d in NAMES:
        device.set(NAMES[d])
        u2.set(16 if d==4 else 4)
        refresh()
        app.after_cancel(job)
        update_values()
        assert last and 2<last.values[3]<4 and selected()==d
        save.invoke()
    assert journal.count==8
    assert journal.path.read_text('utf-8-sig').splitlines()[-1].split(';')[-1].startswith('-')
    window=graph()
    window.withdraw()
    window.destroy()
    reset()
    lab.set(2)
    u2.set(10)
    for f,g,expected in [(1,-1,2.124),(2,-1,.575),(2,1,5.175),(3,2.389404,9.991)]:
        device.set(FETS[f])
        pol.set(-1 if g<0 else 1)
        fine.set(str(abs(g)).replace('.',','))
        enter_gate()
        refresh()
        app.after_cancel(job)
        update_values()
        assert abs(last.values[2]-expected)<.001 and abs(last.gate-g)<.0002,(g,last)
        assert last==decode(encode(last))
        save.invoke()
    assert journal.count==12
    assert '2N7000' in journal.path.read_text('utf-8-sig').splitlines()[-1]
    u1.set(1)
    u2.set(2)
    i2.set(4)
    window=graph()
    bar,canvas=window.winfo_children()
    # Tk не доставляет события мыши скрытому виджету.
    window.transient('')
    window.attributes('-alpha',0)
    window.deiconify()
    window.update()
    bar.winfo_children()[2].invoke()
    window.update_idletasks()
    canvas.event_generate('<Button-1>',x=729,y=70)
    assert not window.winfo_exists() and abs(u1.get()-2.389404)<.000002 and u2.get()==10 and i2.get()==10,(window.winfo_exists(),u1.get(),u2.get())
    selector.current(1)
    selector.event_generate('<<ComboboxSelected>>')
    assert transistor()==2 and u1.get()==0 and u2.get()==0
    u1.set(2)
    u2.set(5)
    polarity[0].invoke()
    assert pol.get()==-1 and u1.get()==0 and u2.get()==0
    for k in (2,0,1):
        bar=main.winfo_children()[0]
        bar.winfo_children()[k].invoke()
        assert lab.get()==(1,2,5)[k] and device.get()==(NAMES[1],FETS[1],bjt.NAMES[1])[k]
    assert polarity[1].cget('state')=='disabled'
    reset()
    for j,d in enumerate(bjt.CODES):
        selector.current(j)
        selector.event_generate('<<ComboboxSelected>>')
        assert matrix()==d and u2.get()==0
        presets.winfo_children()[2].invoke()
        app.after_cancel(job)
        update_values()
        assert abs(last.values[3]-6)<.0001 and last==decode(encode(last))
        assert ('За пределами' in state.cget('text'))==(d<0)
        save.invoke()
    assert journal.count==20
    for d,line in zip(bjt.CODES,journal.path.read_text('utf-8-sig').splitlines()[-8:]):
        assert bjt.NAMES[d] in line and (line.split(';')[-1].startswith('-')==(d<0))
    window=graph()
    window.transient('')
    window.attributes('-alpha',0)
    window.deiconify()
    window.update()
    window.winfo_children()[0].event_generate('<Button-1>',x=100,y=350)
    assert not window.winfo_exists() and 16.7<u2.get()<17
    reset()
    app.update_idletasks()
    temp.cleanup()
    print('Panel OK',app.winfo_reqwidth(),app.winfo_reqheight())
    app.destroy()
else:
    app.mainloop()

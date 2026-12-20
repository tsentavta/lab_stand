"""Два семейства кривых для выбранного положения SA1."""
import math
import tkinter as tk
from tkinter import ttk
from fet import NAMES,DRAINS

def show(parent,s,apply):
    top=tk.Toplevel(parent)
    if parent.state()=='withdrawn':top.withdraw()
    top.title('Работа 2   /   '+NAMES[s.f])
    top.resizable(False,False)
    top.transient(parent)
    ink,dim,grid='#163650','#426176','#d8e5eb'
    colors=['#006e68','#205bae','#b44816']
    bar=tk.Frame(top,bg='white',padx=20,pady=12)
    bar.pack(fill='x')
    tk.Label(bar,bg='white',fg=ink,text=NAMES[s.f],font=('Segoe UI',15,'bold')).pack(side='left')
    mode=tk.IntVar(value=0)
    for k,t in enumerate(('Передаточные','Выходные')):
        ttk.Radiobutton(bar,text=t,variable=mode,value=k,command=lambda:draw()).pack(side='left',padx=13)
    tk.Label(bar,bg='white',fg=dim,text='E2 до 10 В  ·  10 мА  ·  25 °C').pack(side='right')
    c=tk.Canvas(top,width=775,height=463,bg='white',highlightthickness=0)
    c.pack()
    def label(x,y,t,size=10,fg=dim,anchor='w',bold=False):
        return c.create_text(x,y,text=t,fill=fg,anchor=anchor,font=('Segoe UI',size,'bold' if bold else 'normal'))
    def n(x,d=3):
        if abs(x)<.5*10**(-d):x=0
        return f'{x:.{d}f}'.rstrip('0').rstrip('.').replace('.',',')
    def draw():
        c.delete('all')
        out=mode.get()
        groups=s.output if out else s.transfer
        lo,hi=(0,10) if out else (s.threshold,s.maximum)
        peak=math.ceil(max(p.i for g in groups for p in g)*2)/2
        for j in range(6):
            y=320-50*j
            c.create_line(78,y,729,y,fill=grid)
            label(67,y,n(peak*j/5),9,dim,'e')
        for j in range(6):
            x=78+651*j/5
            c.create_line(x,70,x,320,fill=grid)
            label(x,337,n(lo+(hi-lo)*j/5),9,dim,'center')
        label(27,48,'Iс, мА',10,ink)
        label(730,359,'Uси, В' if out else 'Uзи, В',10,ink,'e')
        pts=[]
        for j,group in enumerate(groups):
            x=79+j*211
            color=colors[j]
            c.create_line(x,21,x+25,21,fill=color,width=3)
            label(x+34,21,('Uзи = '+n(s.fixed[j],5) if out else 'E2 = '+n(group[0].d))+' В',11,color,bold=True)
            coords=[(78+651*((p.ud if out else p.ug)-lo)/(hi-lo),320-250*p.i/peak,p) for p in group]
            c.create_line(*[v for a,b,p in coords for v in (a,b)],fill=color,width=2)
            for x,y,p in coords:
                if (p.d in DRAINS if out else p.g in s.gates):
                    c.create_oval(x-3,y-3,x+3,y+3,fill='white',outline=color,width=2)
            pts.extend(coords)
        marker=c.create_oval(0,0,0,0,fill=ink,outline='white',width=1)
        txt=label(26,389,'',11,ink,bold=True)
        label(26,430,'Щелчок перенесёт на панель уставки E1, S1 и E2 с пределом E2 в 10 мА.',10,dim)
        def nearest(ev):
            return min(pts,key=lambda v:(v[0]-ev.x)**2+(v[1]-ev.y)**2)
        def pick(item):
            x,y,p=item
            c.coords(marker,x-5,y-5,x+5,y+5)
            msg=f'Uзи = {n(p.ug,6)} В      Uси = {n(p.ud,5)} В      Iс = {n(p.i,5)} мА      E2 = {n(p.d)} В'
            c.itemconfig(txt,text=msg)
        def choose(ev):
            apply(nearest(ev)[2])
            top.destroy()
        pick(pts[-1])
        c.bind('<Motion>',lambda ev:pick(nearest(ev)))
        c.bind('<Button-1>',choose)
    draw()
    top.bind('<Escape>',lambda e:top.destroy())
    if parent.state()!='withdrawn':top.grab_set()
    return top


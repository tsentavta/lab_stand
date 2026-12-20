"""Просмотр рассчитанной ветви ВАХ. Щелчок возвращает уставку источника на панель."""
import tkinter as tk
import math
from iv import NAMES

def show(parent,points,apply,matrix_name=None):
    d=points[0].dut
    reverse=d<0 if matrix_name else d==4
    name=matrix_name or NAMES[d]
    top=tk.Toplevel(parent)
    if parent.state()=='withdrawn':top.withdraw()
    top.title(('Работа 5   /   ' if matrix_name else 'Работа 1   /   ')+name)
    top.resizable(False,False)
    top.transient(parent)
    c=tk.Canvas(top,width=740,height=488,bg='white',highlightthickness=0)
    c.pack()
    ink,dim,grid='#163650','#426176','#d8e5eb'
    color=['','#1758ac','#008272','#bd4a14','#95406f','#7850aa'][abs(d)]
    def label(x,y,t,size=10,fg=dim,anchor='w',bold=False):
        return c.create_text(x,y,text=t,fill=fg,anchor=anchor,font=('Segoe UI',size,'bold' if bold else 'normal'))
    label(26,27,name+'    /    ВАХ',15,ink,bold=True)
    label(710,27,'ngspice    ·    25 °C    ·    '+str(len(points))+' точек',10,dim,'e')
    label(27,65,'I, мА',10,ink)
    label(713,381,'U, В',10,ink,'e')
    xr=(7 if matrix_name else 14) if reverse else .9
    yr=max(.01,math.ceil(abs(points[-1].i)*100)/100)
    for i in range(6):
        y=82+i*54
        c.create_line(79,y,684,y,fill=grid)
        label(68,y,f'{yr*((-i if reverse else 5-i)/5):.3f}'.replace('.',','),9,dim,'e')
    ticks=7 if reverse else 9
    for i in range(ticks+1):
        x=79+i*605/ticks
        c.create_line(x,82,x,352,fill=grid)
        t=(i/ticks-1 if reverse else i/ticks)*xr
        label(x,364,f'{t:.1f}'.replace('.',','),9,dim,'center')
    if matrix_name and reverse:
        edge=79+605*(1-5/xr)
        c.create_line(edge,82,edge,352,fill='#ac3c15',dash=(4,3))
        label(edge-6,64,'−5 В',10,'#ac3c15','e',True)
        label(376,64,'Обратный пробой только в модели',10,'#ac3c15','center',True)
    xy=[(79+605*(p.u/xr+int(reverse)),352-270*(p.i/yr+int(reverse))) for p in points]
    c.create_line(*[v for pair in xy for v in pair],fill=color,width=3)
    marker=c.create_oval(0,0,0,0,fill=color,outline=ink,width=1)
    txt=label(26,413,'',12,ink,bold=True)
    info=label(26,458,'Наведите курсор на кривую. Щелчок перенесёт уставку E2 на панель.',10,dim)
    def pick(i):
        p=points[i]
        x,y=xy[i]
        c.coords(marker,x-5,y-5,x+5,y+5)
        t=f'U = {p.u:.5f} В      I = {p.i:.5f} мА      E2 = {p.setting:.2f} В'
        if matrix_name:
            if p.R is not None:
                t+=f'      R = {p.R:.2f} Ом' if p.R<10000 else f'      R = {p.R/1000:.2f} кОм'
            note=p.flags+'   •   Только расчёт' if p.flags else 'Щелчок перенесёт уставку E2 на панель.'
            c.itemconfig(info,text=note,fill='#ac3c15' if p.flags else dim)
        if p.limited:t+='     Ограничение'
        c.itemconfig(txt,text=t.replace('.',','))
    def index(ev):
        return min(range(len(xy)),key=lambda i:(xy[i][0]-ev.x)**2+(xy[i][1]-ev.y)**2)
    def choose(ev):
        apply(points[index(ev)].setting)
        top.destroy()
    pick(len(points)-1)
    c.bind('<Motion>',lambda ev:pick(index(ev)))
    c.bind('<Button-1>',choose)
    top.bind('<Escape>',lambda e:top.destroy())
    if not parent.state()=='withdrawn':top.grab_set()
    return top


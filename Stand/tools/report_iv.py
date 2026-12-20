"""Печать ВАХ и таблиц без сглаживания и подмены расчётных точек."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter,MaxNLocator
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.backends.backend_pdf import PdfPages
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'IV'
ink='#102f49';gray='#455d71';grid='#d5e0e6';soft='#eef4f7'
colors={1:'#1758ac',2:'#008272',3:'#bd4a14',4:'#95406f'}
names={1:'Д223',2:'Д9Б',3:'Д814Д, прямая ветвь',4:'Д814Д, обратная ветвь'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'text.color':ink,
    'axes.labelcolor':ink,'axes.edgecolor':grid,'ytick.color':gray,'xtick.color':gray,
    'axes.spines.right':False,'axes.spines.top':False,'pdf.fonttype':42,'axes.axisbelow':True})

def fmt(x,n=3):
    if x is None:return '—'
    if abs(x)<.5*10**(-n):x=0
    return f'{x:.{n}f}'.replace('.',',').replace('-','−')
def dec(x,n=3):
    return fmt(x,n).rstrip('0').rstrip(',')
def txt(f,x,y,s,size=9,c=ink,b=False,ha='left'):
    f.text(x,y,s,ha=ha,va='center',color=c,fontsize=size,weight='bold' if b else 'normal')
def rule(f,x,y,w,c=grid,lw=1):
    f.add_artist(Line2D([x,x+w],[y,y],transform=f.transFigure,lw=lw,color=c))
def rect(f,x,y,w,h,c):
    f.add_artist(Rectangle((x,y),w,h,transform=f.transFigure,facecolor=c,edgecolor='none',zorder=-1))
def page(no,heading,sub):
    f=plt.figure(figsize=(11.69,8.27))
    txt(f,.052,.947,'ЭЛЕКТРОНИКА     /     ЛАБОРАТОРНАЯ РАБОТА 1',9,colors[2],True)
    txt(f,.949,.947,'KiCad   +   ngspice     /     25 °C',9,gray,False,'right')
    rule(f,.052,.925,.897,ink,1.4)
    txt(f,.052,.875,heading,20,ink,True)
    txt(f,.052,.828,sub,9.5,gray)
    rule(f,.052,.068,.897)
    txt(f,.052,.040,'Расчётные ВАХ   /   Приближённые модели без калибровки по экземплярам',8.4,gray)
    txt(f,.949,.040,f'{no}   /   3',9,ink,True,'right')
    return f
def axes(f,area,ylabel='I, мА'):
    a=f.add_axes(area)
    a.set_xlabel('U, В',loc='right',labelpad=3)
    a.set_ylabel(ylabel,loc='top',labelpad=4)
    a.grid(True,color=grid,linewidth=.65)
    a.tick_params(length=0,pad=5,labelsize=8.5)
    for axis in (a.xaxis,a.yaxis):
        axis.set_major_formatter(FuncFormatter(lambda x,pos:dec(x,4)))
    return a
def iv(f,pdf,branches,tables):
    a=axes(f,[.093,.326,.385,.397])
    b=axes(f,[.562,.326,.38,.397])
    txt(f,.052,.768,'Прямые ветви диодов',12,ink,True)
    txt(f,.522,.768,'Стабилитрон Д814Д',12,ink,True)
    for d in range(1,5):
        ax=a if d<3 else b
        t=tables[d]
        data=branches[d]
        ax.plot([p.u for p in data],[p.i for p in data],color=colors[d],lw=2.15,label=names[d])
        ax.scatter([p.u for p in t],[p.i for p in t],s=22,color=colors[d],edgecolor='white',linewidth=.75,zorder=5)
    a.set_xlim(-.02,.84);a.set_ylim(-.3,10.55)
    a.set_xticks([x/10 for x in range(9)])
    a.legend(frameon=False,loc='upper left',borderpad=.85,labelspacing=.8)
    b.set_xlim(-13.6,1.5);b.set_ylim(-10.8,10.8)
    b.set_xticks([-12,-10,-8,-6,-4,-2,0,1])
    b.set_yticks([-10,-8,-6,-4,-2,0,2,4,6,8,10])
    b.axhline(0,color='#8698aa',lw=.8,zorder=1)
    b.axvline(0,color='#8698aa',lw=.8,zorder=1)
    b.text(-12.9,8.9,'Участок стабилизации',weight='bold',size=9,color=colors[4])
    inset=b.inset_axes([.16,.579,.48,.269])
    inset.plot([p.u for p in branches[4]],[p.i for p in branches[4]],lw=1.6,color=colors[4])
    inset.set(xlim=(-12.875,-12.63),ylim=(-10.5,0))
    inset.set_xticks([-12.85,-12.75,-12.65]);inset.set_yticks([-10,-5,0])
    inset.grid(color=grid,lw=.6)
    inset.xaxis.set_major_formatter(FuncFormatter(lambda x,pos:fmt(x,2)))
    inset.tick_params(length=0,pad=2,labelsize=7)
    for d in [3,4]:
        b.text(-8.5,(-7.3 if d==4 else -5.3),('Обратная ветвь' if d==4 else 'Прямая ветвь'),color=colors[d],fontsize=9,weight='bold')
    rect(f,.052,.153,.897,.085,soft)
    for x,d,tag,i in [(.071,1,'Д223   /   3 мА',3),(.345,2,'Д9Б   /   3 мА',3),(.638,4,'Д814Д   /   −3 мА',2)]:
        txt(f,x,.207,tag,9,gray,True)
        txt(f,x,.174,fmt(tables[d][i].u)+' В',13,colors[d],True)
    txt(f,.052,.121,'Точки соответствуют таблицам 1.2–1.5. По оси U отложено напряжение между анодом и катодом.',9.3)
    txt(f,.052,.092,f'Всего {sum(map(len,branches.values()))} рабочих точек. Шаг уставки E2 равен 20 мВ. Последняя точка каждой ветви снята при ограничении тока.',8.8,gray)
    f.savefig(out/'VAH.png',dpi=180)
    pdf.savefig(f);plt.close(f)
def grids(f,pdf,tables):
    for d in (1,2,3,4):
        x=.052+((d-1)%2)*.464
        y=.765-((d-1)//2)*.315
        txt(f,x,y,f'1.{d+1}     {names[d]}',11.5,colors[d],True)
        positions=[.057,.128,.202,.275,.348,.425]
        rect(f,x,y-.055,.433,.034,ink)
        for t,xx in zip(['Iзад, мА','I, мА','U, В','E2, В','R, Ом','r, Ом'],positions):
            txt(f,x+xx,y-.038,t,8.25,'white',True,'right')
        for j,p in enumerate(tables[d]):
            cy=y-.073-j*.0345
            if j%2:rect(f,x,cy-.017,.433,.034,soft)
            for k,(t,xx) in enumerate(zip([dec(p.goal),fmt(p.i,5),fmt(p.u,5),fmt(p.setting,4),fmt(p.R,2),fmt(p.r,2)],positions)):
                txt(f,x+xx,cy,t,8.6,colors[d] if k==1 and p.limited else ink,k==1 and p.limited,'right')
    txt(f,.052,.161,'R = U / I.  Для r = ΔU / ΔI использованы соседние ненулевые точки в порядке строк. E2 — уставка источника.',9.1)
    txt(f,.052,.130,'Цветом отмечен ток ветви при ограничении E2. Часть тока проходит через вход V2. Уставка 10 мА остаётся предельной.',8.8,gray)
    txt(f,.052,.100,'При E2 = 0 смещение V2 создаёт остаток около 0,5 мВ. Значения R и r для нулевой точки не определялись.',8.8,gray)
    pdf.savefig(f);plt.close(f)
def resist(f,pdf,tables):
    for i,(ds,key,ylabel) in enumerate([([1,2,3],'R','R, Ом'),([4],'R','R, кОм'),([1,2,3],'r','r, Ом'),([4],'r','r, Ом')]):
        x=.10+.456*(i%2);y=.533-.338*(i//2)
        a=axes(f,[x,y,.38,.217],ylabel)
        txt(f,x-.04,y+.249,('Прямые ветви' if len(ds)>1 else 'Д814Д, обратная ветвь'),10,ink,True)
        for d in ds:
            pts=[p for p in tables[d] if getattr(p,key)!=None]
            a.plot([p.u for p in pts],[getattr(p,key)/(1000 if i==1 else 1) for p in pts],
                   color=colors[d],label=names[d].split(',')[0],marker={1:'o',2:'s',3:'^',4:'o'}[d],lw=1.45,ms=4.2)
        a.xaxis.set_major_locator(MaxNLocator(nbins=6))
        a.set_ylim(bottom=0)
        if i%2==0:a.legend(frameon=False,ncol=3,loc='upper left',fontsize=8)
    txt(f,.052,.101,'Линии соединяют расчётные точки. Дифференциальное сопротивление отнесено к первой точке интервала.',9,gray)
    pdf.savefig(f);plt.close(f)
def produce(branches,tables):
    with PdfPages(out/'Lab01.pdf',metadata={'Title':'Полупроводниковые диоды. Лабораторная работа 1'}) as pdf:
        iv(page(1,'Вольт-амперные характеристики','Вставка A3 между X11 и X10     /     R1 = 1 кОм     /     Шунт A2 = 0,5 Ом     /     Предел E2 = 10 мА'),pdf,branches,tables)
        grids(page(2,'Результаты моделирования','Таблицы 1.2–1.5. Заданный ток сопоставлен с током через образец. Напряжения и токи приведены до округления АЦП.'),pdf,tables)
        resist(page(3,'Статическое и дифференциальное сопротивления','Сверху показано отношение напряжения к току. Снизу — отношение приращений на интервале между точками.'),pdf,tables)


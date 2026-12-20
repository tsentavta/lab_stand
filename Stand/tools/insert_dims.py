"""Вставки 10. Виды с лицевой стороны. Плоскость панели Z=0, положительная Z к оператору."""
import panel_layout as panel
from pathlib import Path
from math import hypot

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Cartridges'
OUT.mkdir(exist_ok=True)
names=('A3','A4','A5')
titles={'A3':'Диоды','A4':'Полевые транзисторы','A5':'КР198НТ1А'}
projects={'A3':'Insert','A4':'FET','A5':'BJT'}
# Размеры привязаны к гнёздам, а не к растровому изображению панели.
xp={'A3':{'XP1':11,'XP2':10},'A4':{'XP1':1,'XP2':2,'XP3':3},'A5':{'XP1':11,'XP3':10}}
origins={}
width={}
plugs={}
for name in names:
    x,y,w,h,m,ids=panel.modules['A4' if name=='A4' else 'A3/A5']
    assert (h,m)==(80,38) and set(xp[name].values())==set(ids)
    origins[name]=(x,y)
    width[name]=w
    plugs[name]=[(tag,num,panel.sockets[num][0]-x,panel.sockets[num][1]-y) for tag,num in xp[name].items()]

def screws(name):
    return [(x,y) for y in (5.5,74.5) for x in (5.5,width[name]-5.5)]

key=(12,20)
# Центр прорези. Две крайние позиции фиксатора отделяет ход 4 либо 2 мм.
slides={'A3':[('SA1',22,40,3),('SA2',54,40,2)],'A4':[('SA1',46,35,3)],'A5':[]}
# Платы под пайку проводами. Полезная область ограничена двумя крайними опорами.
carriers={'A3':[('VD1+VD2',8,49,24,20),('VD3',44,49,24,20)],
          'A4':[('VT1+R1',8,11,21,19),('VT2+R2',8,50,21,19),('VT3+R3',36,50,21,19)],
          'A5':[('DA1',46,10,24,18)]}
# Обозначение гнезда, X, номера выводов DA1. К шине XP1 относятся 3, 6, 8, 9, 10 и 11.
jacks=[('J'+str(i+1),15+11.5*i,p) for i,p in enumerate(('7','5','4','1+2','12'))]
exitpoint=(30,70)
def holes(name,cover):
    if cover:
        for x,y in screws(name):
            yield ('M2.5',x,y,2.9,2.9)
        for ref,x,y,n in slides[name]:
            yield (ref,x,y,9 if n==3 else 7,5)
    else:
        for ref,num,x,y in plugs[name]:
            yield (ref,x,y,4.5,4.5)
        if name!='A4':
            yield ('K',*key,6.8,6.8)

def switch_drill(n):
    for i in (-1,1):
        yield (i*11,0,2.3,'M2')
        yield (i*7,0,1.8,'TAB')
    cols=5 if n==3 else 3
    for row in (0,1):
        for j in range(cols):
            yield (2*j-(cols-1),-1.25+2.5*row,.8,str(1+row*cols+j))

# Нумерация физических контактов C&K. В моделях KiCad у SA1 и SA2 упрощённые символы.
routing={'A3':{'SA1':['H','SI','GE','Z','H','NC','NC','NC','NC','NC'],
               'SA2':['ZA','Z','ZK','ZK','L','ZA']},
         'A4':{'SA1':['G','G1','G2','G3','G','D','D1','D2','D3','D']},
         'A5':{j:[net] for (j,_,_),net in zip(jacks,['P7','P5','P4','P1_2','P12'])}}
aliases={'A3':{'SA1':['H','SI','GE','Z'],'SA2':['Z','L','ZA','ZK']},
         'A4':{'SA1':['G','G1','G2','G3','D','D1','D2','D3']},
         'A5':{'XP2':['PROBE','P7','P5','P4','P1_2','P12']}}


"""Вариант 16. Узлы Mono и выносные OLED на четырёх отдельных жгутах."""
from mono_project import root,src,xml,tests,ident,read,write
from pathlib import Path
import re,shutil,json,xml.etree.ElementTree as ET
base=root/'Mono'
dest=root/'Compact'
channels=['V1','V2','A1','A2']
ports={f'J{i}' for i in range(1,10)}|{f'DS{i}' for i in range(1,5)}
def jack(i):return 'J'+str(401+i)
def series(i,p):return 'R'+str(401+(i-1)*5+p-3)
def signals(i):return ['3V3','DGND','MOSI','SCK','CS_'+channels[i-1],'DC','RST']
def uid(key):return ident('compact/'+key)
def sheet():
    lib=read(base/'Readout.kicad_sym')
    def item(name):
        start=lib.index('(symbol "'+name+'"')
        return lib[start:lib.index('\n))',start)+3]
    xh=item('OLED').replace('OLED','XH7').replace('"Reference" "D"','"Reference" "J"')
    write(dest/'Readout.kicad_sym',lib.rstrip()[:-1]+'\n'+xh+'\n)\n')
    s=read(base/'Display.kicad_sch').split('(lib_symbols')[0].replace('Индикация','Индикаторы на панели')
    out=[s+'(lib_symbols']
    for name in ['OLED','R','C','XH7']:
        sym=xh if name=='XH7' else item(name)
        out.append(sym.replace('(symbol "'+name+'"','(symbol "Readout:'+name+'"',1))
    out.append(')')
    def key():return f'(uuid "{uid(str(len(out)))}")'
    def note(x,y,t,z=1.6,color='32 65 93'):
        out.append(f'(text "{t}" (exclude_from_sim no) (at {x} {y} 0)(effects (font (size {z} {z})(color {color} 1))(justify left)){key()})')
    def label(x,y,name,local=False):
        tag='label' if local else 'global_label'
        shape='' if local else '(shape passive)'
        out.append(f'({tag} "{name}" {shape} (at {x:.4f} {y:.4f} 180)(effects (font (size 1.26 1.26))(justify right)){key()})')
    def wire(x,x2,y):
        out.append(f'(wire (pts (xy {x:.4f} {y:.4f})(xy {x2:.4f} {y:.4f}))(stroke(width 0)(type default)){key()})')
    def put(r,t,val,x,y,foot,description):
        path='/'+uid('root')+'/'+uid('Display')
        s=f'(symbol (lib_id "Readout:{t}") (at {x:.4f} {y:.4f} 0) (unit 1)(exclude_from_sim yes)(in_bom yes)(on_board {"yes" if foot else "no"})(dnp no){key()}\n'
        short=t in ['R','C']
        for j,(prop,v) in enumerate(zip(['Reference','Value','Footprint','Описание'],[r,val,foot,description])):
            dx,dy,z,vis=0,0,1.27,'(hide yes)'
            if j<2:
                if short:dx,dy,z,vis=(-8.89 if j==0 else 8.89),-1.6,1.22,''
                else:dy,z,vis=-25.4+3.81*j,1.66,''
            s+=f'(property "{prop}" "{v}" (at {x+dx:.4f} {y+dy:.4f} 0)(effects(font(size {z} {z})){vis}))\n'
        for i in range(1,3 if short else 8):
            s+=f'(pin "{i}" (uuid "{uid(r+":"+str(i))}"))'
        out.append(s+f'(instances (project "Compact" (path "{path}" (reference "{r}")(unit 1)))))')
    note(19,20,'03    /    ИНДИКАТОРЫ НА ПАНЕЛИ',3.3)
    note(255,20,'COMPACT   /   16      •      3,3 В      •      SPI1',2)
    note(19,30,'J402–J405 на основной плате. DS1–DS4 подключаются отдельными семижильными жгутами. Разъёмы показаны по номерам контактов.',1.85)
    for i,ch in enumerate(channels,1):
        a,b=20.32+194.31*((i-1)%2),86.36+88.9*((i-1)//2)
        j=jack(i)
        ds=f'DS{i}'
        note(a,b-36.83,f'{ch}      /      {j}     →     {ds}',2.45,'21 108 126')
        note(a+127,b-36.83,'ПАНЕЛЬ',1.64,'21 108 126')
        put(j,'XH7','B7B-XH-A',a+92.71,b,'Connector_JST:JST_XH_B7B-XH-A_1x07_P2.50mm_Vertical','К '+ds+' / '+ch)
        put(ds,'OLED','OLED / '+ch,a+160.02,b,'','Waveshare 0,96″ D, SSD1315. На панели, через '+j+'.')
        for p,(name,pad) in enumerate(zip(signals(i),['VCC','GND','DIN','CLK','CS','DC','RES']),1):
            y=b+(p-4)*5.08
            label(a+22.86,y,name)
            if p<=2:wire(a+22.86,a+77.47,y)
            else:
                r=series(i,p)
                put(r,'R','33',a+43.18,y,'Resistor_SMD:R_0805_2012Metric','Начальное значение для подбора по фронтам '+pad+' на '+ds)
                wire(a+22.86,a+36.83,y)
                wire(a+49.53,a+77.47,y)
                label(a+77.47,y,ch+'_'+pad,True)
            wire(a+139.7,a+144.78,y)
            label(a+139.7,y,name if p<=2 else ch+'_'+pad,p>2)
        y=b+26.67
        put('C'+str(i+2),'C','1u',a+43.18,y,'Capacitor_SMD:C_1206_3216Metric','Развязка 3,3 В на плате у '+j)
        wire(a+22.86,a+36.83,y)
        wire(a+49.53,a+66.04,y)
        label(a+22.86,y,'3V3')
        out.append(f'(global_label "DGND" (shape passive)(at {a+66.04:.4f} {y:.4f} 0)(effects(font(size 1.26 1.26))(justify left)){key()})')
        note(a+94,b+26.67,'Шаг XH 2,50 мм   →   OLED 2,54 мм',1.55)
    note(20,220,'Монтаж жгута     /     1 VCC     2 GND     3 DIN     4 CLK     5 CS     6 DC     7 RES',2.2)
    note(20,231,'Нумерация прямая. Со стороны экрана VCC находится справа. Сверить маркировку модуля перед включением.',1.72)
    note(20,240,'Выбор CS активен при низком уровне. Выбирать один модуль. Начальные 33 Ом уточнить по осциллограммам на конце жгута.',1.72)
    note(20,249,'C3–C6 установлены на плате у разъёмов. Проверить 3,3 В у самих модулей при включении всех пикселей.',1.72)
    return '\n'.join(out)+'\n(embedded_fonts no))\n'
def project():
    dest.mkdir(exist_ok=True)
    for name in ['B3P-VH.step','MB1136.step','sym-lib-table','Power.kicad_sym','PCB4.kicad_sym','AssemblyIO.kicad_sym']:
        shutil.copyfile(base/name,dest/name)
    for name in ['PCB2.pretty','Mono.pretty']:shutil.copytree(base/name,dest/name,dirs_exist_ok=True)
    write(dest/'fp-lib-table','\n'.join(l for l in read(base/'fp-lib-table').splitlines() if 'PCB3.pretty' not in l)+'\n')
    pro=json.loads(read(base/'Mono.kicad_pro'))
    remap={old:uid('root' if page=='Mono' else page) for old,page in pro['sheets']}
    pro['meta']['filename']='Compact.kicad_pro'
    pro['sheets']=[[remap[u],p.replace('Mono','Compact')] for u,p in pro['sheets']]
    write(dest/'Compact.kicad_pro',json.dumps(pro,ensure_ascii=False,indent=2)+'\n')
    for _,page in pro['sheets']:
        s=sheet() if page=='Display' else read(base/(('Mono' if page=='Compact' else page)+'.kicad_sch'))
        for a,b in remap.items():s=s.replace(a,b)
        for a,b in [('(project "Mono"','(project "Compact"'),('(rev "15")','(rev "16")'),('MONO   /   15','COMPACT   /   16'),
                    ('ЭЛЕКТРОНИКА     •     15','ЭЛЕКТРОНИКА     •     16'),('412 × 204 мм','300 × 180 мм'),
                    ('опытный вариант 15','опытный вариант 16'),('J401    порт от J308','J402–J405    жгуты 1 к 1'),
                    ('Модули на стороне B.Cu','Модули DS1–DS4 на панели'),('J1–J9 и J401','J1–J9'),
                    ('МОНОПЛАТА','COMPACT 16'),('Единая плата','Compact 16')]:
            s=s.replace(a,b)
        write(dest/(page+'.kicad_sch'),s)
if __name__=='__main__':project()

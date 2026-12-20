"""Плата коммутации. Группы лепестков с общей механикой разведены отдельными жгутами."""
from pathlib import Path
import os,sys,json,subprocess,csv,re
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
dest=root/'PCB4'
base=root/'Assembly'
bin=Path(os.getenv('KICAD_BIN','C:/Program Files/KiCad/10.0/bin'))
cli=str(bin/'kicad-cli.exe')
libs=bin.parent/'share'/'kicad'/'footprints'
sys.path.insert(0,str(root/'tools'))
X,Y,W,H=130,18,200,94
posts=[(6,6),(101,6),(194,6),(6,88),(92,88),(194,88)]
def read(p):return p.read_text('utf-8-sig')
def write(p,s):p.write_text(s,encoding='utf8')
def table(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,delimiter=';').writerows(rows)
def rows(p):
    return list(csv.reader(read(p).splitlines(),delimiter=';'))[1:]
def split(s):
    return s.replace('[','.').replace(']','')
wiring={split(p):net for net,t,_ in rows(root/'Switching'/'Wiring.csv') for p in t.split(', ')}
inputs={a:(b,s) for _,a,b,s,n in rows(base/'Harness.csv') if re.fullmatch(r'J[1-9]\.\d',a)}
# Номера соединителей панели не пересекаются с J1…J10, J1xx…J4xx.
panel={
'J501':('S1','2 5 1 6 C1 C2','Полярность E1'),
'J502':('S4','2 6 C1 1 3 C2','Затвор и исток'),
'J503':('S1','C3 9','Знак для STM32'),
'J504':('S4','C3 10 11','Код работы'),
'J505':('S2','6 2 1 3 C1 C2 5 7','Подача E2'),
'J506':('S2','C3 9 11','Диапазон E2'),
'J507':('S3','6 2 1 3 5 7 C1 C2','Измерение V2'),
'J508':('S3','9 11 10 C3','Свободный шунт'),
'J510':('X','1 2 3','Вставка A4'),
'J511':('X','10 11 12 13 14','Вставки A3, A5 и JP1'),
'J512':('X','15 16 17 18 19 20','R1 и JP2')}
ports={f'J{i}':[(q,inputs[q][0]) for q in inputs if q.startswith(f'J{i}.')] for i in range(1,10)}
desc=dict(zip(ports,['E1','E2','Диапазон E2','Код STM32','V1','V2','A1','A2','Опора IGND']))
for ref,(device,numbers,title) in panel.items():
    ports[ref]=[('X'+p+'.1','X'+p) if device=='X' else (device+'.'+p,device+'['+p+']') for p in numbers.split()]
    desc[ref]=title
for ref,val in [('R5','10k'),('R6','100k')]:
    ports[ref]=[(ref+'.1',''),(ref+'.2','')]
    desc[ref]=val
assert sorted(a for ls in ports.values() for a,_ in ls)==sorted(wiring)
def fp(r):
    if r.startswith('H'):return 'MountingHole:MountingHole_3.2mm_M3'
    if r.startswith('R'):return 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal'
    if r=='J9':return 'Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.1mm'
    n=len(ports[r])
    return f'Connector_JST:JST_XH_B{n}B-XH-A_1x{n:02d}_P2.50mm_Vertical'
def value(r):
    if r.startswith('R'):return desc[r]
    if r=='J9':return 'IGND'
    return f'B{len(ports[r])}B-XH-A'
def project():
    import draw as d
    d.counter=47000
    d.sheet.clear()
    d.lib.clear()
    doc=d.uid()
    dest.mkdir(exist_ok=True)
    def design(r,x,y):
        n=len(ports[r])
        isr=r.startswith('R')
        model='R' if isr else 'XH'+str(n) if n>1 else 'Wire'
        if not model in d.lib:
            if isr:
                g=d.path((-3,-1),(3,-1),(3,1),(-3,1),(-3,-1))
                pins=[('1',-6,0,0,3),('2',6,0,180,3)]
            else:
                h=(n-1)*4
                g=d.path((-6,-2),(0,-2),(0,h+2),(-6,h+2),(-6,-2))
                for i in range(n):
                    g+=d.circ(-1.25,4*i,.54)+d.path((-.71,4*i),(0,4*i))+d.st(-4,4*i,str(i+1),1.43)
                pins=[(str(i+1),4,i*4,180,4) for i in range(n)]
            d.sym(model,r[0],g,pins)
            d.lib[model]=d.lib[model].replace('in_bom no','in_bom yes').replace('on_board no','on_board yes').replace('exclude_from_sim no','exclude_from_sim yes')
        rx,ry=(x,y-3.8) if isr else (x-3,y-5)
        fields=d.prop('Reference',r,rx,ry)+d.prop('Value',value(r),x,y+4,not isr)+d.prop('Footprint',fp(r),x,y,True)+d.prop('Описание',desc[r],x,y,True)
        tags=''.join(f'(pin "{i}" (uuid "{d.uid()}"))' for i in range(1,n+1))
        d.put(f'(symbol (lib_id "PCB4:{model}") (at {d.xy(x,y)} 0) (unit 1) (exclude_from_sim yes) (in_bom yes) (on_board yes) (dnp no) (uuid "{d.uid()}")\n'+fields+'\n'+tags+f'\n(instances (project "PCB4" (path "/{doc}" (reference "{r}") (unit 1)))))')
        if not isr:d.text(x+3,y-5,desc[r],1.84,d.blue,True)
        for i,(src,to) in enumerate(ports[r]):
            z=y+4*i if not isr else y
            left=isr and i==0
            x1=x-6 if left else x+6 if isr else x+4
            x2=x-10 if left else x+10 if isr else x+8
            d.wire((x1,z),(x2,z))
            if left:d.put(f'(label "{wiring[src]}" (at {d.xy(x2,z)} 180) {d.font(1.8,"right bottom")} (uuid "{d.uid()}"))')
            else:d.label(x2,z,wiring[src])
            if to:d.text(x+27,z-.6,to,1.64,d.muted)
    d.text(15,17,'PCB4     /     КОММУТАЦИЯ',3.55,d.navy,True)
    d.text(125,17,'ЭЛЕКТРОНИКА     •     14          /          ПЛАТА И ВНЕШНИЕ КОНТАКТЫ',2.15,d.blue,True)
    d.text(15,25,'Слева в колодке указан номер контакта. Справа от имени цепи указан вывод ответного узла или лепесток переключателя.',1.83)
    panels=[(15,73,'01','Питание и приборы'),(78,136,'02','Знак и код работы'),(141,199,'03','Галеты S2 и S3'),(204,262,'04','Гнёзда панели'),(267,315,'05','Привязка')]
    for a,b,num,s in panels:d.panel(a,b,32,178,num,s)
    for x,group in [(26,[(1,48),(2,62),(3,76),(5,90),(6,104),(7,118),(8,132),(9,146)]),
                    (89,[(4,48),(503,71),(504,87),(501,108),(502,141)]),
                    (152,[(505,48),(506,88),(507,110),(508,150)]),
                    (215,[(510,48),(511,73),(512,107)])]:
        for r,y in group:design('J'+str(r),x,y)
    for i,(ref,y) in enumerate([('R5',54),('R6',94)]):
        design(ref,291,y)
    for i,s in enumerate(['R5 задаёт потенциал','свободного шунта через','контакт S3[C3].']):
        d.text(268,65+4*i,s,1.8)
    for i,s in enumerate(['R6 снимает заряд затвора','в работах 1 и 5. В работе 2','эта ветвь разомкнута.']):
        d.text(268,105+4*i,s,1.8)
    for i,s in enumerate(['J3.2 идёт отдельно к J104.2.','RNG_N соединяется с E2_N','только на PCB1.','','J9 идёт к J307 до S2.','DGND выведен только','на J4, J503 и J504.']):
        d.text(268,131+5*i,s,1.74,d.orange if i<3 else d.muted)
    for i,s in enumerate(['Съёмные детали','JP1     X13 — X14','R1       X16 — X17   /   1 кОм','JP2     X19 — X20']):
        d.text(208,146+i*6,s,1.86,d.navy,i==0)
    d.text(16,186,'ПЕРЕКЛЮЧАТЕЛИ    /    ВНЕ ПЛАТЫ',2.15,d.navy,True)
    for i,s in enumerate(['S1     Полярность E1.  C1 и C2 меняют знак, C3 замыкает NEG на DGND при «−».',
        'S2     Галета A.  Питание E2 и диапазон. Контакт S2[10] свободен.',
        'S3     Галета B.  Измерение V2 и подключение R5 к свободной ветви.',
        'S4     Галета C.  Затвор, исток и сигналы FET, LAB5. Вал S2–S4 общий.',
        'У всех галет положения 1, 2, 5 соответствуют группам 1/5/9, 2/6/10 и 3/7/11.',
        'Перед переключением обнулить E1, E2 и перевести оба выхода в OFF.']):
        d.text(16,193+i*5.25,s,1.85,d.orange if i==5 else d.muted)
    d.text(161,186,'ПОДКЛЮЧЕНИЕ',2.15,d.navy,True)
    d.text(161,193,'J1–J3 к PCB1. J4–J9 к PCB2. Нумерация жгутов прямая.',1.88)
    d.text(161,198,'J501–J508 к S1–S4. J510–J512 к X1–X3 и X10–X20.',1.88)
    syms='\n'.join(v.replace('(symbol "'+k+'"','(symbol "PCB4:'+k+'"',1) for k,v in d.lib.items())
    header=f'(kicad_sch (version 20250114) (generator "stand") (uuid "{doc}") (paper "A3")\n(title_block (title "PCB4   /   Блок коммутации") (company "Электроника   /   Стенд") (rev "14") (comment 1 "Схема электрическая принципиальная"))\n'
    write(dest/'PCB4.kicad_sch',header+'(lib_symbols\n'+syms+')\n'+'\n'.join(d.sheet)+'\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n')
    write(dest/'PCB4.kicad_sym','(kicad_symbol_lib (version 20241209) (generator "stand")\n'+'\n'.join(d.lib.values())+')\n')
    write(dest/'sym-lib-table','(sym_lib_table (version 7) (lib (name "PCB4")(type "KiCad")(uri "$'+'{KIPRJMOD}/PCB4.kicad_sym")(options "")(descr "")))\n')
    tbl=['(fp_lib_table (version 7)']
    for l in sorted({fp(r).split(':')[0] for r in list(ports)+['H1']}):
        tbl.append('(lib (name "'+l+'")(type "KiCad")(uri "$'+'{KICAD10_FOOTPRINT_DIR}/'+l+'.pretty")(options "")(descr ""))')
    write(dest/'fp-lib-table','\n'.join(tbl)+')\n')
    pro=json.loads(read(root/'PCB3'/'PCB3.kicad_pro'))
    pro['meta']['filename']='PCB4.kicad_pro'
    pro['sheets']=[[doc,'PCB4']]
    pro['net_settings']['classes'][0].update(clearance=.3,track_width=.4)
    pro['board']['design_settings']['rules'].update(min_clearance=.3,min_track_width=.3)
    pro['board']['design_settings']['track_widths']=[0,.3,.4,.5,.6,.8]
    write(dest/'PCB4.kicad_pro',json.dumps(pro,indent=2))
    for args in [['export','netlist','--format','kicadxml','-o','PCB4.xml'],['erc','-o','erc.rpt','--exit-code-violations'],['export','svg','-o','./']]:
        subprocess.run([cli,'sch',*args,'PCB4.kicad_sch'],cwd=dest,check=True)
if __name__=='__main__':project()

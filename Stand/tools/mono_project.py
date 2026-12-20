"""Вариант 15. Иерархия четырёх функциональных узлов на одной плате."""
from pathlib import Path
import xml.etree.ElementTree as ET
import json,re,shutil,uuid
root=Path(__file__).resolve().parents[1]
dest=root/'Mono'
def src(i):return root/f'PCB{i}'
def ident(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'lab_stand/Mono/'+key))
def write(path,s):path.write_text(s,encoding='utf8')
def read(path):return path.read_text(encoding='utf8')
def xml(i):return ET.parse(src(i)/f'PCB{i}.xml')
pages=['Power','Meters','Display','Switching']
titles=['Питание E1 и E2','Измерители и STM32','Индикаторы V1, V2, A1, A2','Коммутация и гнёзда']
ports={'J401',*[f'J{i}' for i in range(1,10)]}
tests={f'J{i}':(2,5.08) for i in [102,103,303,304]}
tests.update(J104=(2,2.5),J302=(4,2.5),J305=(2,2.5),J306=(2,2.5),J307=(1,0),J308=(10,2.54))
aliases={'V1P':'E1_P','V1N':'E1_N','V2P':'V2_P','V2N':'V2_N','I1P':'F_P','I1N':'DRAIN',
         'I2P':'KAT','I2N':'SENSE','IGND':'E2_N','RNG_N':'E2_N'}
common=set(aliases.values())|set('NEG FET LAB5 DGND 3V3 SCK MOSI DC RST CS_V1 CS_V2 CS_A1 CS_A2 E2_P RANGE'.split())
def land(ref):
    n,p=tests[ref]
    name=f'Probe_{n}_{p:g}'.replace('.','_')
    s=f'''(footprint "{name}" (version 20250114)(generator "pcbnew")(layer "F.Cu")(attr through_hole exclude_from_pos_files exclude_from_bom)
(property "Reference" "REF**" (at 0 -2) (layer "F.SilkS") (effects (font (size 1 1)(thickness 0.16))))
(property "Value" "{name}" (at 0 2) (layer "F.Fab") (effects (font (size 1 1)(thickness 0.15))))
'''
    for j in range(n):
        x,y=((j%2)*p,(j//2)*p) if n==10 else (j*p,0)
        s+=f'(pad "{j+1}" thru_hole {"circle" if j else "rect"} (at {x} {y})(size 1.5 1.5)(drill 0.7)(layers "*.Cu" "*.Mask"))\n'
    write(dest/'Mono.pretty'/(name+'.kicad_mod'),s+')\n')
    return 'Mono:'+name

def component(m):
    s=m[0]
    ref=re.search(r'property "Reference" "([^"]+)"',s)[1]
    if ref not in ports|tests.keys():return s
    s=s.replace('(in_bom yes)','(in_bom no)')
    if ref in ports:s=s.replace('(on_board yes)','(on_board no)')
    for key,value in [('Footprint','' if ref in ports else land(ref)),('Value','PORT' if ref in ports else 'TP'),
                      ('Описание','Порт листа, без монтажа' if ref in ports else 'Контрольные площадки, без монтажа')]:
        s=re.sub(r'(\(property "'+key+r'" )"[^"]*"',r'\1"'+value+'"',s)
    return s
def global_label(m):
    name=aliases.get(m[1],m[1])
    if name not in common:return m[0]
    return f'(global_label "{name}" (shape passive) {m[2]} (effects (font (size 1.18 1.18)) (justify {m[3]})) {m[4]})'
def project():
    dest.mkdir(exist_ok=True)
    (dest/'Mono.pretty').mkdir(exist_ok=True)
    for name in ['fp','sym']:
        table=name+'-lib-table'
        rows=set()
        for i in range(1,5):
            rows.update(re.findall(r'\(lib \(name .*?\(descr ""\)\)',read(src(i)/table)))
        if name=='fp':rows.add('(lib (name "Mono")(type "KiCad")(uri "$'+'{KIPRJMOD}/Mono.pretty")(options "")(descr ""))')
        write(dest/table,'('+name+'_lib_table (version 7)\n'+'\n'.join(sorted(rows))+')\n')
    for i in (1,3,2,4):
        for f in src(i).glob('*.kicad_sym'):shutil.copyfile(f,dest/f.name)
        for f in src(i).glob('*.pretty'):shutil.copytree(f,dest/f.name,dirs_exist_ok=True)
    for i,name in [(1,'B3P-VH.step'),(2,'MB1136.step')]:shutil.copyfile(src(i)/name,dest/name)
    pro=json.loads(read(src(2)/'PCB2.kicad_pro'))
    pro['meta']['filename']='Mono.kicad_pro'
    uid=ident('root')
    pro['sheets']=[[uid,'Mono']]
    top=f'''(kicad_sch (version 20250114) (generator "stand") (uuid "{uid}") (paper "A4")
(title_block (title "Лабораторный стенд   /   Единая плата") (rev "15") (company "Электроника"))
(lib_symbols)
'''
    def note(x,y,t,size=1.65,c='34 69 98'):
        return f'(text "{t}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {size} {size})(color {c} 1)) (justify left)) (uuid "{ident(t)}"))\n'
    top+=note(19,22,'МОНОПЛАТА    /    ЛАБОРАТОРНЫЙ СТЕНД',3.65)
    top+=note(19,32,'Работы 1, 2 и 5     •     412 × 204 мм     •     4 слоя     •     опытный вариант 15',2,'17 109 118')
    desc=[['J101    +5 В, P0','J105–J108    органы управления','J102–J104    контроль E1, E2 и RANGE'],
          ['J301    +5 В, DGND','M1    NUCLEO-F401RE, USB','J302–J308    контроль измерений и SPI'],
          ['DS1–DS4    SSD1315, 3,3 В','J401    порт от J308','Модули на стороне B.Cu'],
          ['J501–J508    переключатели S1–S4','J510–J512    гнёзда панели','J1–J9    порты листа']]
    for i,page in enumerate(pages,1):
        sid=ident(page)
        pro['sheets'].append([sid,page])
        x,y=20.32+(i-1)%2*133.35,48.26+(i-1)//2*53.34
        top+=f'''(sheet (at {x} {y})(size 120.65 31.75)(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no)
(stroke (width 0.4)(type solid)(color 18 105 130 1))(fill (color 236 246 246 1))(uuid "{sid}")
(property "Sheetname" "{page}" (at {x} {y-1.27} 0)(effects (font (size 1.7 1.7))(justify left bottom)))
(property "Sheetfile" "{page}.kicad_sch" (at {x} {y+33.02} 0)(effects (font (size 1.36 1.36))(justify left top)))
(instances (project "Mono" (path "/{uid}" (page "{i+1}")))))
'''
        top+=note(x+5,y+5.8,'0'+str(i)+'    '+titles[i-1],2.22,'17 109 118')
        for j,t in enumerate(desc[i-1]):top+=note(x+5,y+13+6.6*j,t)
        s=read(src(i)/f'PCB{i}.kicad_sch')
        s=re.sub(r'\(project "PCB\d" \(path "/[^"]+"',f'(project "Mono" (path "/{uid}/{sid}"',s)
        s=re.sub(r'\(uuid "([^"]+)"',lambda m:'(uuid "'+ident(page+m[1])+'"',s)
        s=re.sub(r'(?ms)^\(symbol \(lib_id .*?\(instances .*?$',component,s)
        s=re.sub(r'(?m)^\(label "([^"]+)" (\(at [^)]+\)) .*?\(justify (left|right).*?(\(uuid "[^"]+"\))\)',global_label,s)
        s=s.split('(sheet_instances')[0].split('(embedded_fonts')[0]
        if i==1:
            s+=f'(global_label "RANGE" (shape passive) (at 229.8700 344.1700 180) (effects (font (size 1.18 1.18))(justify right)) (uuid "{ident("range")}"))\n'
        s=re.sub(r'\(rev "\d+"\)','(rev "15")',s)
        s=re.sub(r'PCB\d +/ +1[1-4]"','MONO   /   15"',s).replace(f'PCB{i}   /   ',f'0{i}   /   ')
        s=s.replace('Жгут от STM32','Шина от STM32').replace('10 жил, контакт 1 к 1','шина на плате').replace('Контакты 1–10 соединить с J401 по номерам.','J308 — контроль шины к листу Display.')
        s=s.replace('J1–J3 к PCB1. J4–J9 к PCB2. Нумерация жгутов прямая.','J1–J9 — порты схемы. Связь между узлами по меди платы.')
        s=s.replace('PCB1 • Источники','01   /   Источники').replace('PCB4     /     КОММУТАЦИЯ','04     /     КОММУТАЦИЯ')
        s=s.replace('ЭЛЕКТРОНИКА     •     14','ЭЛЕКТРОНИКА     •     15')
        s=s.replace('J3.2 идёт отдельно к J104.2.','От J506.2 и J506.3 проложена').replace('RNG_N соединяется с E2_N','отдельная дорожка E2_N').replace('только на PCB1.','до площадки J104.2.')
        s=s.replace('DGND выведен только','На листе Switching DGND').replace('на J4, J503 и J504.','идёт к J4, J503 и J504.')
        s=s.replace('Плата контроллера и измерительные каналы','Контроллер и измерительные каналы').replace('Индикация   •   к J401','Индикация   •   SPI1')
        write(dest/(page+'.kicad_sch'),s+'(embedded_fonts no))\n')
    top+=note(20,147,'Связи листов заданы глобальными метками. J1–J9 и J401 — порты без посадочных мест. TP — группы контрольных площадок.')
    top+=note(20,155,'J101 и J301 подключить отдельными парами от J10. Не объединять цепи P0, DGND, E1_N и E2_N на плате.',1.64,'156 79 21')
    top+=note(20,163,'Диапазон S2.C3 подключён к J506. Возврат проложен отдельно до J104.2. Перед переключением отключить оба выхода.')
    write(dest/'Mono.kicad_sch',top+'(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n')
    write(dest/'Mono.kicad_pro',json.dumps(pro,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':project()

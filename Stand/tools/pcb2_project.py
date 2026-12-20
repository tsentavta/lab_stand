"""Отдельный проект PCB2 из листа Meters. CN7 и CN10 по UM1724, таблица 29."""
from pathlib import Path
import re,csv,json,os,sys,subprocess,shutil,uuid
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
base=root/'Assembly'
dest=root/'PCB2'
bin=Path(os.getenv('KICAD_BIN','C:/Program Files/KiCad/10.0/bin'))
libs=bin.parent/'share'/'kicad'/'footprints'
cli=str(bin/'kicad-cli.exe')
def read(p):return p.read_text(encoding='utf-8-sig')
def write(p,s):p.write_text(s,encoding='utf8')
def table(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,delimiter=';').writerows(rows)
mapping=dict(zip('7.6 7.8 6.4 6.6 5.9 5.10 8.1 8.2 8.3 5.6 5.4 9.5 9.3 5.3 5.2 5.1 9.8'.split(),
                 '7.6 7.8 7.16 7.20 10.5 10.3 7.28 7.30 7.32 10.11 10.15 10.29 10.33 10.17 10.19 10.21 10.23'.split()))
full=[f'{cn}.{i}' for cn in [7,10] for i in range(1,39)]
unused=[s for s in full if s not in mapping.values()]
peers=['J10','J4','J5','J6','J7','J8','J9','J401']
def fp(r):
    if r=='M1':return 'PCB2:MB1136_Morpho_64'
    if r.startswith('H'):return 'MountingHole:MountingHole_3.2mm_M3'
    if r.startswith('PS'):return 'Converter_DCDC:Converter_DCDC_TRACO_TMR-1-xxxx_Single_THT'
    if r.startswith('F'):return 'Fuse:Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open'
    if r.startswith('RS'):return 'Resistor_SMD:R_2512_6332Metric'
    if r.startswith('R'):return 'Resistor_SMD:R_'+('1206_3216Metric' if int(r[1:]) in [311,312,313,314,315,316,319,320,321,322,323,324] else '0805_2012Metric')
    if r.startswith('C'):return 'Capacitor_SMD:C_'+('1210_3225Metric' if r=='C1' else '1206_3216Metric' if r in ['C2','C18','C19','C22','C23','C26','C27'] else '0805_2012Metric')
    if r.startswith('U'):return 'Package_SO:'+('TSSOP-10_3x3mm_P0.5mm' if r in ['U2','U4','U5','U6'] else 'SOIC-8_3.9x4.9mm_P1.27mm')
    if r=='J301':return 'Connector_Phoenix_MSTB:PhoenixContact_MSTBVA_2,5_2-G-5,08_1x02_P5.08mm_Vertical'
    if r=='J302':return 'Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical'
    if r in ['J305','J306']:return 'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical'
    if r in ['J303','J304']:return 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal'
    if r=='J307':return 'Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.1mm'
    if r=='J308':return 'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical'
    raise ValueError(r)
def module():
    lib=dest/'PCB2.pretty'
    lib.mkdir(exist_ok=True)
    m=['(footprint "MB1136_Morpho_64" (version 20250114) (generator "pcbnew") (layer "F.Cu") (attr through_hole)',
       '(descr "STM32 NUCLEO-F401RE MB1136, ST UM1724 figure 5 and table 29. Two female 2x19 sockets.")',
       '(property "Reference" "REF**" (at 35 15) (layer "F.SilkS") (effects (font (size 1 1)(thickness 0.16))))',
       '(property "Value" "MB1136_Morpho_64" (at 35 41) (layer "F.Fab") (effects (font (size 1 1)(thickness 0.15))))']
    def rect(x,y,a,b,l,w):
        m.append(f'(fp_rect (start {x} {y})(end {a} {b})(stroke (width {w})(type default))(fill none)(layer "{l}"))')
    # Границы двух деталей, установленных на PCB2. Модуль на высоте, его контур дан на F.Fab и проверяется в STEP.
    for cx in [3.25,64.21]:rect(cx-1.78,29.92,cx+4.32,79.2,'F.CrtYd',.05)
    rect(0,0,70,82.5,'F.Fab',.1)
    rect(0,0,70,82.5,'F.SilkS',.16)
    rect(43,-1.5,51,6.6,'F.SilkS',.16)
    for cn,x in [(7,3.25),(10,64.21)]:
        rect(x-1.42,30.28,x+3.96,78.84,'F.SilkS',.15)
        for i in range(38):
            shape='rect' if i==0 else 'circle'
            m.append(f'(pad "{cn}.{i+1}" thru_hole {shape} (at {x+(i%2)*2.54:.3f} {31.70+(i//2)*2.54:.3f}) (size 1.7 1.7) (drill 1.0)(layers "*.Cu" "*.Mask"))')
    m.append('(model "$'+'{KIPRJMOD}/MB1136.step" (offset (xyz 0 0 0))(scale (xyz 1 1 1))(rotate (xyz 0 0 0))))')
    write(lib/'MB1136_Morpho_64.kicad_mod','\n'.join(m))
def project():
    dest.mkdir(exist_ok=True)
    module()
    text=read(base/'Meters.kicad_sch')
    uid=re.search(r'\(uuid "([^"]+)"',text)[1]
    text=re.sub(r'\(instances \(project "Assembly" \(path "/[^"]+"',f'(instances (project "PCB2" (path "/{uid}"',text)
    text=re.sub(r'\(hierarchical_label "([^"]+)" \(shape \w+\)',r'(label "\1"',text)
    text=text.replace('(rev "08")','(rev "12")').replace('ЭЛЕКТРОНИКА    /    08     •     04','PCB2    /    12').replace('Межлистовые соединения','Внешние соединения')
    text=text.replace('Лист не предназначен для выпуска платы без проверки макета.','M1 — номера CN7 и CN10, ST morpho. Перед серией проверить макет.')
    text=text.replace('Цифровой измерительный блок','PCB2   /   Цифровой измерительный блок')
    def convert(s):
        s=re.sub(r'(\((?:number|pin) ")(\d+\.\d+)"',lambda m:m[1]+mapping[m[2]]+'"',s)
        return re.sub(r'\(text "([^"\n]+)"',lambda m:'(text "'+re.sub(r'\b\d+\.\d+\b',lambda x:mapping.get(x[0],x[0]),m[1])+'"',s)
    def symbol(s):
        start=s.index('(symbol "Nucleo_1_1"')
        end=s.index('\n))',start)
        extra=[]
        for i,num in enumerate(unused):
            x,y=-20.32+1.27*(i%30),-22.86-1.27*(i//30)
            extra.append(f'(pin no_connect line (at {x:.3f} {y:.3f} 0)(length 0) hide (name "NC" (effects (font (size 1 1)))) (number "{num}" (effects (font (size 1 1)))))')
        p=s.rindex('(symbol "Nucleo_0_1"',0,start)
        return s[:p]+convert(s[p:end])+'\n'+'\n'.join(extra)+s[end:]
    text=symbol(text)
    write(dest/'Readout.kicad_sym',symbol(read(base/'Readout.kicad_sym')))
    shutil.copyfile(base/'AssemblyIO.kicad_sym',dest/'AssemblyIO.kicad_sym')
    write(dest/'sym-lib-table','\n'.join(l for l in read(base/'sym-lib-table').splitlines() if not ('Power' in l or 'Switching' in l))+'\n')
    cats={'MountingHole'}
    def change(m):
        b=m[0]
        r=re.search(r'\(property "Reference" "([^"]+)"',b)[1]
        if r=='M1':
            b=convert(b)
            b=b.replace('(instances ',''.join(f'(pin "{n}" (uuid "{uuid.uuid5(uuid.NAMESPACE_DNS,"pcb2-morpho-"+n)}"))' for n in unused)+'(instances ')
        if r.startswith('J') and r!='J308':
            b=re.sub(r'(\(property "Описание" "[^"]*?)J3(?:04|05|06|07|08|09|10)',lambda m:m[1]+peers[int(r[1:])-301],b)
        x,y=re.search(r'\(at (\S+) (\S+)',b).groups()
        cat,id=fp(r).split(':')
        if cat!='PCB2':
            assert (libs/(cat+'.pretty')/(id+'.kicad_mod')).exists(),id
            cats.add(cat)
        return b.replace('(property "Описание"',f'(property "Footprint" "{fp(r)}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))(property "Описание"')
    text,count=re.subn(r'(?ms)^\(symbol \(lib_id .*?\(instances \(project "PCB2" .*?$',change,text)
    assert count==87,count
    write(dest/'PCB2.kicad_sch',text)
    libtable=['(fp_lib_table (version 7)','(lib (name "PCB2")(type "KiCad")(uri "$'+'{KIPRJMOD}/PCB2.pretty")(options "")(descr ""))']
    for l in sorted(cats):libtable.append('(lib (name "'+l+'")(type "KiCad")(uri "$'+'{KICAD10_FOOTPRINT_DIR}/'+l+'.pretty")(options "")(descr ""))')
    write(dest/'fp-lib-table','\n'.join(libtable)+')\n')
    pro=json.loads(read(root/'PCB1'/'PCB1.kicad_pro'))
    pro['meta']['filename']='PCB2.kicad_pro'
    pro['sheets']=[[uid,'PCB2']]
    ds=pro['board']['design_settings']
    ds['rules'].update(min_clearance=.16,min_track_width=.18,min_via_diameter=.6,min_via_annular_width=.14,min_through_hole_diameter=.3,min_hole_clearance=.2,min_text_height=.75,min_text_thickness=.12)
    ds['track_widths']=[0,.2,.22,.25,.3,.4,.55,.8,1.2]
    ds['via_dimensions'][1]={'diameter':.65,'drill':.3}
    pro['net_settings']['classes'][0].update(clearance=.18,track_width=.25,via_diameter=.65,via_drill=.30)
    write(dest/'PCB2.kicad_pro',json.dumps(pro,indent=2))
    for args in [['export','netlist','--format','kicadxml','-o','PCB2.xml'],['erc','-o','erc.rpt','--exit-code-violations']]:
        subprocess.run([cli,'sch',*args,'PCB2.kicad_sch'],cwd=dest,check=True)
if __name__=='__main__':project()

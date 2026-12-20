"""PCB3 для панели 09. Порядок контактных площадок дан при взгляде со стороны окна."""
from pathlib import Path
import os,sys,json,shutil,subprocess,csv,re
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
dest=root/'PCB3'
base=root/'Assembly'
bin=Path(os.getenv('KICAD_BIN','C:/Program Files/KiCad/10.0/bin'))
cli=str(bin/'kicad-cli.exe')
libs=bin.parent/'share'/'kicad'/'footprints'
sys.path.insert(0,str(root/'tools'))
from panel_layout import byref
X,Y,W,H=24,26,396,40
active=(21.74,11.18)
ya=11.4
yp=2.2-ya
yh=26-1.9-ya
centers=[(byref['DS'+str(i)].x-X,byref['DS'+str(i)].y-Y) for i in range(1,5)]
posts=[(x,y) for y in (5.5,34.5) for x in (6,79,185,291,365)]
channels=['V1','V2','A1','A2']
header=['VCC','GND','DIN','CLK','CS','DC','RES']
def read(p):return p.read_text('utf-8-sig')
def write(p,s):p.write_text(s,encoding='utf8')
def table(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,delimiter=';').writerows(rows)
def fp(r):
    if r.startswith('H'):return 'MountingHole:MountingHole_3.2mm_M3'
    if r.startswith('DS'):return 'PCB3:Waveshare_OLED_096_D'
    if r.startswith('C'):return 'Capacitor_SMD:C_1206_3216Metric'
    if r=='J401':return 'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical'
    raise ValueError(r)
def footprint():
    lib=dest/'PCB3.pretty'
    lib.mkdir(exist_ok=True)
    ls=['(footprint "Waveshare_OLED_096_D" (version 20250114)(generator "pcbnew")(layer "F.Cu")(attr through_hole)',
        '(descr "0.96 inch OLED Module D SSD1315. Origin at luminous centre. Socket 1x07 + two M2 spacers.")',
        '(property "Reference" "REF**" (at 0 -14) (layer "F.SilkS") (effects (font (size 1 1)(thickness 0.16))))',
        '(property "Value" "Waveshare_OLED_096_D" (at 0 0) (layer "F.Fab") (effects (font (size 1 1)(thickness 0.15))))']
    def rect(x,y,u,v,l,w):ls.append(f'(fp_rect (start {x} {y})(end {u} {v})(stroke (width {w})(type default))(fill none)(layer "{l}"))')
    rect(-13.6,-ya-.6,13.6,26-ya+.8,'F.CrtYd',.05)
    rect(-13,-ya,13,26-ya,'F.Fab',.12)
    rect(-13.2,-ya-.2,13.2,26-ya+.2,'F.SilkS',.16)
    rect(-10.87,-5.59,10.87,5.59,'F.Fab',.10)
    rect(-8.97,yp-1.35,8.97,yp+1.35,'F.SilkS',.13)
    for i in range(1,8):
        x=(4-i)*2.54
        ls.append(f'(pad "{i}" thru_hole {"rect" if i==1 else "circle"} (at {x:.2f} {yp:.2f})(size 1.7 1.7)(drill 1.0)(layers "*.Cu" "*.Mask"))')
    for x in (-11.2,11.2):
        ls.append(f'(pad "" np_thru_hole circle (at {x} {yh:.2f})(size 2.6 2.6)(drill 2.6)(layers "*.Cu" "*.Mask"))')
    ls.append('(model "$'+'{KIPRJMOD}/OLED_D.step" (offset (xyz 0 0 0))(scale (xyz 1 1 1))(rotate (xyz 0 0 0))))')
    write(lib/'Waveshare_OLED_096_D.kicad_mod','\n'.join(ls))
def project():
    dest.mkdir(exist_ok=True)
    footprint()
    text=read(base/'Displays.kicad_sch')
    uid=re.search(r'\(uuid "([^"]+)"',text)[1]
    text=re.sub(r'\(instances \(project "Assembly" \(path "/[^"]+"',f'(instances (project "PCB3" (path "/{uid}"',text)
    text=re.sub(r'\(hierarchical_label "([^"]+)" \(shape \w+\)',r'(label "\1"',text)
    text=text.replace('(rev "08")','(rev "13")').replace('ЭЛЕКТРОНИКА    /    08     •     05','PCB3    /    13').replace('Цифровая индикация','PCB3   /   Цифровая индикация')
    text=text.replace('Waveshare 0,96 дюйма,','Waveshare 0,96 дюйма (D),').replace('Номера относятся к жгуту.','Контакт 1 VCC справа со стороны окна.')
    text=text.replace('Waveshare 0,96″, SSD1315, 128 × 64. Номера выводов относятся к жгуту. Сверить маркировку модулей до подключения.','Waveshare 0,96″ (D), SSD1315. Вид со стороны экрана, слева направо — RES, DC, CS, CLK, DIN, GND, VCC.')
    cats={'MountingHole'}
    def edit(m):
        s=m[0]
        r=re.search(r'\(property "Reference" "([^"]+)"',s)[1]
        x,y=re.search(r'\(at (\S+) (\S+)',s).groups()
        cat,id=fp(r).split(':')
        if cat!='PCB3':
            assert (libs/(cat+'.pretty')/(id+'.kicad_mod')).is_file(),id
            cats.add(cat)
        return s.replace('(property "Описание"',f'(property "Footprint" "{fp(r)}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))(property "Описание"')
    text,cnt=re.subn(r'(?ms)^\(symbol \(lib_id .*?\(instances \(project "PCB3" .*?$',edit,text)
    assert cnt==9,cnt
    for name in ['Readout.kicad_sym','AssemblyIO.kicad_sym','sym-lib-table']:shutil.copyfile(base/name,dest/name)
    # Лист использует только две из четырёх исходных библиотек.
    write(dest/'sym-lib-table','\n'.join(l for l in read(base/'sym-lib-table').splitlines() if 'Switching' not in l and 'Power' not in l)+'\n')
    write(dest/'PCB3.kicad_sch',text)
    tbl=['(fp_lib_table (version 7)','(lib (name "PCB3")(type "KiCad")(uri "$'+'{KIPRJMOD}/PCB3.pretty")(options "")(descr ""))']
    for l in sorted(cats):tbl.append('(lib (name "'+l+'")(type "KiCad")(uri "$'+'{KICAD10_FOOTPRINT_DIR}/'+l+'.pretty")(options "")(descr ""))')
    write(dest/'fp-lib-table','\n'.join(tbl)+')\n')
    pro=json.loads(read(root/'PCB2'/'PCB2.kicad_pro'))
    pro['meta']['filename']='PCB3.kicad_pro'
    pro['sheets']=[[uid,'PCB3']]
    pro['net_settings']['classes'][0].update(clearance=.20,track_width=.25)
    pro['board']['design_settings']['rules'].update(min_clearance=.20,min_track_width=.20)
    write(dest/'PCB3.kicad_pro',json.dumps(pro,indent=2))
    for args in [['export','netlist','--format','kicadxml','-o','PCB3.xml'],['erc','-o','erc.rpt','--exit-code-violations']]:
        subprocess.run([cli,'sch',*args,'PCB3.kicad_sch'],cwd=dest,check=True)
if __name__=='__main__':project()


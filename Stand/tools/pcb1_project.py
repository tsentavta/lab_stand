"""Плата питания 11. Схемы Power 06 и Assembly 08 остаются неизменными."""
from pathlib import Path
import re,json,os,csv,shutil,subprocess
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
dest=root/'PCB1'
dest.mkdir(exist_ok=True)
base=root/'Power'
bin=Path(os.getenv('KICAD_BIN','C:/Program Files/KiCad/10.0/bin'))
libs=bin.parent/'share'/'kicad'/'footprints'
cli=str(bin/'kicad-cli.exe')
switches={'J105':'RV102','J106':'SW101','J107':'RV202','J108':'SW201'}
rename={v:k for k,v in switches.items()}|{f'J{i}':f'J10{i}' for i in range(1,5)}
def fp(ref):
    if ref.startswith('RV'):return 'Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical'
    if ref.startswith('R'):return 'Resistor_SMD:R_1206_3216Metric'
    if ref.startswith('C'):
        size={'01':'1210_3225','03':'1210_3225','04':'1210_3225','08':'1206_3216'}.get(ref[-2:],'0805_2012')
        return f'Capacitor_SMD:C_{size}Metric'
    if ref.startswith('PS'):return 'Converter_DCDC:Converter_DCDC_TRACO_TMR-1-xxxx_Dual_THT'
    if ref.startswith('F'):return 'Fuse:Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open'
    if ref.startswith('D'):return 'Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal'
    if ref.startswith('JP'):return 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
    if ref in ('J106','J108'):return 'Connector_JST:JST_VH_B3P-VH_1x03_P3.96mm_Vertical'
    if ref in ('J104','J105','J107'):
        n=2 if ref=='J104' else 3
        return f'Connector_JST:JST_XH_B{n}B-XH-A_1x0{n}_P2.50mm_Vertical'
    if ref=='J101':return 'Connector_Phoenix_MSTB:PhoenixContact_MSTBVA_2,5_2-G-5,08_1x02_P5.08mm_Vertical'
    if ref in ('J102','J103'):return 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal'
    if ref.startswith('H'):return 'MountingHole:MountingHole_3.2mm_M3'
    if ref in ('U104','U204'):return 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
    if ref in ('U103','U203'):return 'Package_TO_SOT_SMD:SOT-223-3_TabPin2'
    if ref in ('Q1','U101','U201','U102','U202'):return 'Package_TO_SOT_SMD:SOT-23'
    raise ValueError(ref)

def project():
    text=(base/'Power.kicad_sch').read_text(encoding='utf8')
    text=text.replace('(project "Power"','(project "PCB1"').replace('S2.3','S2.C3')
    text=text.replace('Источники E1 и E2','PCB1 • Источники E1 и E2').replace('(rev "06")','(rev "11")').replace('ЭЛЕКТРОНИКА     /     06','PCB1     /     11')
    text=text.replace('Показано положение OFF.','К тумблеру на панели.').replace('Первый вариант схемы для макета.','J105, J107 — к RV102, RV202. J106, J108 — к SW101, SW201.')
    text=re.sub(r'\bJ([1-4])\b',r'J10\1',text)
    partlibs=set()
    def edit(m):
        body=m[0]
        r=re.search(r'\(property "Reference" "([^"]+)"',body).group(1)
        new=rename.get(r,r)
        if new in switches:
            body=body.replace('"'+r+'"','"'+new+'"')
            val='10k LIN' if r.startswith('RV') else 'ON / OFF'
            body=body.replace('"'+val+'"','"'+r+'"')
            body=body.replace('(property "Описание" "', '(property "Описание" "Разъём к '+r+'. На панели ')
        lib=fp(new)
        cat,mod=lib.split(':')
        partlibs.add(cat)
        assert (libs/(cat+'.pretty')/(mod+'.kicad_mod')).exists(),lib
        xx,yy=re.search(r'\(at (\S+) (\S+)',body).groups()
        field=f'(property "Footprint" "{lib}" (at {xx} {yy} 0) (effects (font (size 1.27 1.27)) (hide yes)))'
        return body.replace('(property "Описание"',field+'(property "Описание"')
    text,count=re.subn(r'(?ms)^\(symbol \(lib_id .*?^\(instances .*?$',edit,text)
    assert count==73,count
    partlibs.add('MountingHole')
    (dest/'PCB1.kicad_sch').write_text(text,encoding='utf8')
    for f in ['sym-lib-table','Power.kicad_sym']:shutil.copyfile(base/f,dest/f)
    (dest/'fp-lib-table').write_text('(fp_lib_table (version 7)\n'+''.join(
        ' (lib (name "'+l+'")(type "KiCad")(uri "$'+'{KICAD10_FOOTPRINT_DIR}/'+l+'.pretty")(options "")(descr ""))\n'
        for l in sorted(partlibs))+')\n',encoding='utf8')
    pro=json.loads((base/'Power.kicad_pro').read_text(encoding='utf8'))
    pro['meta']['filename']='PCB1.kicad_pro'
    pro['sheets'][0][1]='PCB1'
    pro['board']={'design_settings':{'rules':{'min_clearance':.23,'min_track_width':.25,
        'min_via_diameter':.8,'min_via_annular_width':.16,'min_through_hole_diameter':.35,
        'min_copper_edge_clearance':.5,'min_hole_clearance':.25,'min_hole_to_hole':.3,
        'min_silk_clearance':.15,'min_text_height':.8,'min_text_thickness':.13},
        'track_widths':[0,.3,.4,.5,.65,.8,1.0,1.2],'via_dimensions':[{'diameter':0,'drill':0},{'diameter':.85,'drill':.4}]}}
    pro['net_settings']={'classes':[{'name':'Default','clearance':.25,'track_width':.35,'via_diameter':.85,'via_drill':.4}],'meta':{'version':4}}
    (dest/'PCB1.kicad_pro').write_text(json.dumps(pro,indent=2),encoding='utf8')
    subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o','PCB1.xml','PCB1.kicad_sch'],cwd=dest,check=True)
    subprocess.run([cli,'sch','erc','-o','erc.rpt','--exit-code-violations','PCB1.kicad_sch'],cwd=dest,check=True)
if __name__=='__main__':project()

"""Импорт цепей A5 непосредственно из SPICE и XML, выгруженных KiCad."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

folder=Path(__file__).resolve().parents[1]/'BJT'

def nets(path):
    return {n.get('name').lstrip('/'):{(p.get('ref'),p.get('pin')) for p in n.findall('node')}
            for n in ET.parse(path).findall('nets/net')}

def library():
    pins=nets(folder/'BJT.xml')
    expected={'BUS':{('DA1',str(i)) for i in [3,6,8,9,10,11]}|{('XP1','1')},
              'PROBE':{('XP2','1'),('XP3','1')},
              'unconnected-(DA1-B5-Pad13)':{('DA1','13')},
              'unconnected-(DA1-C5-Pad14)':{('DA1','14')}}
    for j,key in enumerate(('7','5','4','1_2','12'),2):
        expected['P'+key]={('XP2',str(j))}|{('DA1',n) for n in key.split('_')}
    if pins!=expected:raise ValueError(('Проверить нумерацию выводов A5',pins))
    lines=[line.strip().replace('/','') for line in (folder/'BJT.cir').read_text('utf8').splitlines()
           if line.strip() and not line.startswith(('.','*'))]
    if sorted(lines)!=['XDA1 P1_2 P1_2 BUS P4 P5 BUS P7 BUS BUS BUS BUS P12 unconnected-_DA1-B5-Pad13_ unconnected-_DA1-C5-Pad14_ KR198',
                       'XP2 PROBE P7 P5 P4 P1_2 P12 PATCH']:
        raise ValueError(('Проверить выводы в списке SPICE',lines))
    # При неверном выборе полярности не подключаем образец.
    return ((folder/'models.lib').read_text('utf8')+'\n* Вставка A5 из BJT.cir\n.subckt BJT_BOARD H L\n'
            +'.if (lab==5 && bjt>=1 && bjt<=5 && (rev5==0 || (rev5==1 && (bjt==2 || bjt==4 || bjt==5))))\n'
            +'Xleads H L BUS PROBE MOUNT5\n'+'\n'.join(lines)+'\n'
            +'.else\nRopen H L 1T\n.endif\n.ends BJT_BOARD\n')

def export(cli):
    for args in [['erc','--exit-code-violations','-o','erc.rpt'],
                 ['export','netlist','--format','spice','-o','BJT.cir'],
                 ['export','netlist','--format','kicadxml','-o','BJT.xml'],
                 ['export','pdf','--no-background-color','--exclude-pdf-property-popups','-o','BJT.pdf']]:
        subprocess.run([cli,'sch',*args,'BJT.kicad_sch'],cwd=folder,check=True)
    (folder/'bjt.lib').write_text(library(),'utf8')


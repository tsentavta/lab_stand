"""Сборка трёхполюсника из схемы KiCad с проверкой назначения выводов."""
import subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

folder=Path(__file__).resolve().parents[1]/'FET'

def library():
    lines=[line.strip().replace('/','') for line in (folder/'FET.cir').read_text('utf8').splitlines()
           if line.strip() and not line.startswith(('.','*'))]
    expected=['R1 G1 S 10Meg','R2 G2 S 10Meg','R3 G3 S 10Meg',
              'XSA1 G G1 G2 G3 D D1 D2 D3 PICK_FET','XVT1 D1 G1 S J303',
              'XVT2 D2 G2 S M305','XVT3 D3 G3 S M7000']
    if sorted(lines)!=expected:
        raise ValueError(f'Проверить схему FET и порядок выводов. {lines}')
    xml=ET.parse(folder/'FET.xml')
    nodes={n.get('name').lstrip('/'):set((m.get('ref'),m.get('pin')) for m in n.findall('node'))
           for n in xml.findall('nets/net')}
    want={'G':{('XP1','1'),('SA1','1')},'D':{('XP2','1'),('SA1','5')},'S':{('XP3','1')}}
    for j in range(1,4):
        vt,r=f'VT{j}',f'R{j}'
        want[f'G{j}']={('SA1',str(1+j)),(vt,'2'),(r,'1')}
        want[f'D{j}']={('SA1',str(5+j)),(vt,'1')}
        want['S'].update([(vt,'3'),(r,'2')])
    if nodes!=want:raise ValueError(nodes)
    return ((folder/'models.lib').read_text('utf8')+'\n* FET.cir + эквивалент для проверки стенда\n'
            +'.subckt FET_BOARD G D S\n.if (lab==2 && fet>0)\n'+'\n'.join(sorted(lines))+'\n'
            +'.else\nR3 G S {rgtest}\nR4 D S {rdtest}\n.endif\n.ends FET_BOARD\n')

def export(cli):
    for args in [['erc','--exit-code-violations','-o','erc.rpt'],
                 ['export','netlist','--format','spice','-o','FET.cir'],
                 ['export','netlist','--format','kicadxml','-o','FET.xml'],
                 ['export','pdf','--no-background-color','--exclude-pdf-property-popups','-o','FET.pdf']]:
        subprocess.run([cli,'sch',*args,'FET.kicad_sch'],cwd=folder,check=True)
    (folder/'fet.lib').write_text(library(),'utf8')


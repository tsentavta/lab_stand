"""Проверка цепей вставки и сборка подсхемы из списка соединений KiCad."""
from pathlib import Path
import subprocess,os
root=Path(__file__).resolve().parents[1]
folder=root/'Insert'
def library():
    lines=[line.strip().replace('/','') for line in (folder/'Insert.cir').read_text('utf8').splitlines()
           if line.strip() and not line.startswith(('.','*'))]
    expected=['DVD1 SI L D223_EDU','DVD2 GE L D9B_EDU','DVD3 ZA ZK D814D_EDU',
              'XSA1 H SI GE Z PICK','XSA2 Z L ZA ZK FLIP']
    if sorted(lines)!=expected:
        raise ValueError(f'Проверить выводы и полярность вставки. {lines}')
    return ((folder/'diodes.lib').read_text('utf8')+'\n* Insert.cir + тестовый эквивалент при снятой вставке\n'
            +'.subckt INSERT H L\n.if (lab==1 && dut>0)\n'+'\n'.join(sorted(lines))+'\n'
            +'.else\nRbench H L {lab==5 && bjt>0 ? 1T : rtest}\n.endif\n.ends INSERT\n')
def export(cli):
    for args in [['erc','--exit-code-violations','-o','erc.rpt'],
                 ['export','netlist','--format','spice','-o','Insert.cir'],
                 ['export','netlist','--format','kicadxml','-o','Insert.xml'],
                 ['export','pdf','--no-background-color','--exclude-pdf-property-popups','-o','Insert.pdf']]:
        subprocess.run([cli,'sch',*args,'Insert.kicad_sch'],cwd=folder,check=True)
    (folder/'insert.lib').write_text(library(),'utf8')
if __name__=='__main__':
    export(Path(os.environ.get('KICAD_BIN',r'C:\Program Files\KiCad\10.0\bin'))/'kicad-cli.exe')


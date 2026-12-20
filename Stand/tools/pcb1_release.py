"""Выпуск производственных слоёв из сохранённого проекта KiCad 10."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb1_project import *

def run(*args):
    subprocess.run([cli,*args],cwd=dest,check=True)
if __name__=='__main__':
    os.environ['KICAD10_FOOTPRINT_DIR']=str(libs)
    os.environ['KICAD10_3DMODEL_DIR']=str(libs.parent/'3dmodels')
    pcb='PCB1.kicad_pcb'
    run('sch','erc','--exit-code-violations','-o','erc.rpt','PCB1.kicad_sch')
    run('sch','export','netlist','--format','kicadxml','-o','PCB1.xml','PCB1.kicad_sch')
    for form,out in [('json','DRC.json'),('report','drc.rpt')]:
        run('pcb','drc','--all-track-errors','--schematic-parity','--refill-zones',
            '--severity-all','--exit-code-violations','--format',form,'-o',out,pcb)
    (dest/'Gerber').mkdir(exist_ok=True)
    run('pcb','export','gerbers','--layers','F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts',
        '--no-protel-ext','--precision','6','--subtract-soldermask','--check-zones',
        '--use-drill-file-origin','-o','Gerber/',pcb)
    run('pcb','export','drill','--format','excellon','--drill-origin','plot',
        '--excellon-units','mm','--excellon-zeros-format','decimal','--excellon-separate-th',
        '--excellon-oval-format','route','--generate-report','--report-path','Drill.rpt',
        '-o','Gerber/',pcb)
    (dest/'Stencil').mkdir(exist_ok=True)
    run('pcb','export','gerbers','--layers','F.Paste','--precision','6','--no-protel-ext',
        '--use-drill-file-origin','-o','Stencil/',pcb)
    run('pcb','export','pos','--format','csv','--units','mm','--side','front','--smd-only',
        '--use-drill-file-origin','-o','SMD.csv',pcb)
    run('pcb','export','ipcd356','-o','PCB1.d356',pcb)
    for face,side in [('Front','F'),('Back','B')]:
        run('pcb','export','svg','--mode-single','--layers',side+'.Cu,Edge.Cuts',
            '--page-size-mode','2','--exclude-drawing-sheet','--drill-shape-opt','2',
            '-o',face+'.svg',pcb)
    if '--3d' in sys.argv:
        run('pcb','export','step','--force','--drill-origin','--cut-vias-in-body','-o','PCB1.step',pcb)
        run('pcb','render','--width','1440','--height','1060','--zoom','1.18',
            '--side','top','--background','opaque','-o','PCB1.png',pcb)
        run('pcb','render','--quality','high','--floor','--width','1680','--height','1160',
            '--zoom','1.08','--rotate','328,0,345','--side','top','--background','opaque',
            '-o','Assembly.png',pcb)

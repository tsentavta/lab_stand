"""Выпуск производственных слоёв из сохранённого проекта KiCad 10."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from pcb2_project import *

def run(*args):
    subprocess.run([cli,*args],cwd=dest,check=True)
if __name__=='__main__':
    os.environ['KICAD10_FOOTPRINT_DIR']=str(libs)
    os.environ['KICAD10_3DMODEL_DIR']=str(libs.parent/'3dmodels')
    pcb='PCB2.kicad_pcb'
    run('sch','erc','--exit-code-violations','-o','erc.rpt','PCB2.kicad_sch')
    run('sch','export','svg','-o','./','PCB2.kicad_sch')
    run('sch','export','netlist','--format','kicadxml','-o','PCB2.xml','PCB2.kicad_sch')
    for form,out in [('json','DRC.json'),('report','drc.rpt')]:
        run('pcb','drc','--all-track-errors','--schematic-parity','--refill-zones',
            '--severity-all','--exit-code-violations','--format',form,'-o',out,pcb)
    (dest/'Gerber').mkdir(exist_ok=True)
    run('pcb','export','gerbers','--layers','F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts',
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
    run('pcb','export','ipcd356','-o','PCB2.d356',pcb)
    for face,side in [('Front','F'),('Ground','In1'),('Power','In2'),('Back','B')]:
        run('pcb','export','svg','--mode-single','--layers',side+'.Cu,Edge.Cuts',
            '--page-size-mode','2','--exclude-drawing-sheet','--drill-shape-opt','2',
            '-o',face+'.svg',pcb)
    if '--3d' in sys.argv:
        run('pcb','export','step','--force','--drill-origin','--cut-vias-in-body','-o','PCB2.step',pcb)
        run('pcb','render','--width','1800','--height','950','--zoom','1.75',
            '--side','top','--background','opaque','-o','PCB2.png',pcb)
        run('pcb','render','--quality','high','--floor','--width','1840','--height','1100',
            '--zoom','1.34','--rotate','329,0,349','--side','top','--background','opaque',
            '-o','Assembly.png',pcb)

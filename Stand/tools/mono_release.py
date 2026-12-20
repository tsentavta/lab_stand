"""Выпуск производственных слоёв из сохранённого проекта KiCad 10."""
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mono_project import *
import subprocess,os
cli=Path(os.environ.get('KICAD10_BIN',r'C:\Program Files\KiCad\10.0\bin'))/'kicad-cli.exe'
libs=cli.parents[1]/'share'/'kicad'/'footprints'

def run(*args):
    subprocess.run([cli,*args],cwd=dest,check=True)
if __name__=='__main__':
    os.environ['KICAD10_FOOTPRINT_DIR']=str(libs)
    os.environ['KICAD10_3DMODEL_DIR']=str(libs.parent/'3dmodels')
    pcb='Mono.kicad_pcb'
    if '--render' not in sys.argv:
        run('sch','erc','--exit-code-violations','-o','erc.rpt','Mono.kicad_sch')
        run('sch','export','pdf','-o','Mono.pdf','Mono.kicad_sch')
        run('sch','export','netlist','--format','kicadxml','-o','Mono.xml','Mono.kicad_sch')
        for form,out in [('json','DRC.json'),('report','drc.rpt')]:
            run('pcb','drc','--all-track-errors','--schematic-parity','--refill-zones','--save-board',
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
        run('pcb','export','ipcd356','-o','Mono.d356',pcb)
        for face,side in [('Front','F'),('Ground','In1'),('Power','In2'),('Back','B')]:
            run('pcb','export','svg','--mode-single','--layers',side+'.Cu,Edge.Cuts',
                '--page-size-mode','2','--exclude-drawing-sheet','--drill-shape-opt','2',
                '-o',face+'.svg',pcb)
    if '--3d' in sys.argv:
        run('pcb','export','step','--force','--drill-origin','--cut-vias-in-body','-o','Mono.step',pcb)
    if '--3d' in sys.argv or '--render' in sys.argv:
        # Не наследовать пользовательский фильтр, скрывающий детали THT.
        import tempfile
        config=tempfile.TemporaryDirectory()
        os.environ['KICAD_CONFIG_HOME']=config.name
        for side,name,angle,h,zoom,extra in [('top','Mono','0,0,0',1320,1.64,[]),('bottom','Rear','0,0,0',1320,1.64,[]),('top','Assembly','330,0,354',1380,1.39,['--quality','high','--floor'])]:
            run('pcb','render',*extra,'--width','2230','--height',str(h),'--zoom',str(zoom),
                '--rotate',angle,'--side',side,'--background','opaque','-o',name+'.png',pcb)

"""Проверка фактических цепей из XML KiCad и выводов из спецификации."""
import xml.etree.ElementTree as ET
import json
from pathlib import Path
import subprocess,sys,os
folder=Path(__file__).resolve().parents[1]/'Hardware'
if '--export' in sys.argv:
    cli=Path(os.environ.get('KICAD_BIN',r'C:\Program Files\KiCad\10.0\bin'))/'kicad-cli.exe'
    for args in [['erc','--exit-code-violations','-o','erc.rpt'],
                 ['export','netlist','--format','kicadxml','-o','Readout.xml'],
                 ['export','pdf','--no-background-color','--exclude-pdf-property-popups','-o','Readout.pdf']]:
        subprocess.run([cli,'sch',*args,'Readout.kicad_sch'],cwd=folder,check=True)
root=ET.parse(folder/'Readout.xml').getroot()
net={}
for wire in root.findall('nets/net'):
    name=wire.get('name').lstrip('/')
    for node in wire.findall('node'):
        ref=node.get('ref')
        pin=node.get('pin')
        assert pin not in net.get(ref,{}),(ref,pin)
        net.setdefault(ref,{})[pin]=None if name.startswith('unconnected-') else name
expected=json.loads((folder/'pins.json').read_text('utf8'))
assert net==expected,[(r,k,net.get(r,{}).get(k),v) for r,row in expected.items() for k,v in row.items() if net.get(r,{}).get(k)!=v]
def pin(ref,*names):
    assert [net[ref][str(i+1)] for i in range(len(names))]==list(names),ref
pin('J1','5V_IN','DGND')
pin('J2','DGND','NEG','FET','LAB5')
pin('J7','IGND')
pin('U2','V1N',None,'V1N','AP1','AN1','V1N','V1N','5V_V1','VD1','VC1')
pin('U4','5V_V2',None,'V2N','AP2','AN2','V2N','V2N','5V_V2','VD2','VC2')
pin('U5','IGND','IGND',None,'IDATA','ICLK','5V_I','IGND','IGND','IN1','IP1')
pin('U6','IGND','5V_I',None,'IDATA','ICLK','5V_I','IGND','IGND','IN2','IP2')
for i,name in enumerate(['V1','V2','A1','A2'],1):
    pin('DS'+str(i),'3V3','DGND','MOSI','SCK','CS_'+name,'DC','RST')
for i in ('1','2'):
    pin('RS'+i,'I'+i+'P','I'+i+'N')
    pin('U'+('1' if i=='1' else '3'),'BP'+i,'BP'+i,'INP'+i,'V'+i+'N','REF'+i,'BN'+i,'BN'+i,'5V_V'+i)
for i,(g,s,sd,sc) in enumerate([('V1N','5V_V1','VD1','VC1'),('V2N','5V_V2','VD2','VC2'),('IGND','5V_I','IDATA','ICLK')],1):
    pin('U'+str(6+i),s,sd,sc,g,'DGND','SCL','SDA','3V3')
    ps=net['PS'+str(i)]
    assert ps=={'1':'DGND','2':'VIN'+str(i),'4':s,'6':g}
assert net['M1']==dict(zip('7.6 7.8 6.4 6.6 5.9 5.10 8.1 8.2 8.3 5.6 5.4 9.5 9.3 5.3 5.2 5.1 9.8'.split(),
          '5V_IN DGND 3V3 DGND SDA SCL NEG FET LAB5 SCK MOSI DC RST CS_V1 CS_V2 CS_A1 CS_A2'.split()))
# Консервативная проверка: соединяем между собой все выводы обычных компонентов,
# а у изоляторов и DC/DC только выводы внутри каждой стороны.
groups=[]
def connect(nets):
    new=set(nets)-{None}
    for group in groups[:]:
        if group & new:
            groups.remove(group)
            new.update(group)
    groups.append(new)
for key,row in net.items():
    if key in ['U7','U8','U9'] or key.startswith('PS'):
        split=2 if key.startswith('PS') else 4
        for first in (True,False):connect([n for k,n in row.items() if (int(k)<=split)==first])
    else:connect(row.values())
assert len(groups)==4
for group in groups:assert len(group & {'DGND','V1N','V2N','IGND'})==1
report=f'KiCad XML OK. {len(net)} parts, {sum(map(len,net.values()))} pins, {len(groups)} distinct domains on the measurement board. No external wiring included.\n'
print(report)
(folder/'connectivity.txt').write_text(report+'\n'.join(' '.join(sorted(g)) for g in groups)+'\n','utf8')


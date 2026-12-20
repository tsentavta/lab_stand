from pathlib import Path
import tempfile,unittest,csv,io,sys
from datetime import datetime
from digital import select,Meters,encode,decode,Journal,HEADER

class TestDigital(unittest.TestCase):
    def test_select(self):
        for maximum in (30,100):
            for sign in (-1,1):
                prev=1
                for a,want in [(0,1),(1,1),(1.01,10),(.91,10),(.9,1),(10,10),
                               (10.01,maximum),(maximum,maximum),(9.1,maximum),(9,10),(.5,1)]:
                    prev=select(sign*a,prev,maximum)
                    self.assertEqual(prev,want)
    def test_over(self):
        for a in (100.001,-101,float('inf'),float('nan')):
            with self.assertRaises(ValueError):select(a,1,100)
    def test_sign(self):
        for pol in [-1,1]:
            m=Meters().sample(2,pol,(2,10,5,0))
            self.assertEqual(m.gate,2*pol)
            self.assertAlmostEqual(m.device,9.9975)
            self.assertEqual(m.ranges,(10,10,10,1))
        m=Meters().sample(5,1,(2,15,0,10))
        self.assertIsNone(m.gate)
        self.assertAlmostEqual(m.device,14.995)
    def test_adc(self):
        adc=Meters()
        for u,i in [(0.01,.25),(.5,1),(1,5),(9.95,10),(25,99),(30,100)]:
            s=adc.sample(2,1,(u,u,i,i))
            self.assertEqual(s,decode(encode(s)))
            for x,y,lsb in [(u,s.values[0],{1:.000078125,10:.0003125,30:.00125}[s.ranges[0]]),
                            (i,s.values[2],.000625 if s.ranges[2]==100 else .00015625)]:
                self.assertLessEqual(abs(x-y),lsb/2+.00000051)
    def test_bad_packet(self):
        msg=encode(Meters().sample(1,-1,(2,10,0,4)))
        for broken in (msg[1:],msg[:-4],msg.replace(b'M1',b'M2'),b'abc',msg*3):
            with self.assertRaises(ValueError):decode(broken)
    def test_split(self):
        adc=Meters()
        samples=[adc.sample(n,-1,(1.2,25,0,10)) for n in (1,2,5)]
        wire=b''.join(map(encode,samples))
        with tempfile.TemporaryDirectory() as folder:
            log=Journal(folder)
            buf=b''
            for i in range(0,len(wire),7):
                buf+=wire[i:i+7]
                while b'\n' in buf:
                    line,buf=buf.split(b'\n',1)
                    log.append(line)
            self.assertEqual(log.count,3)
            with log.path.open(encoding='utf-8-sig',newline='') as fp:rows=list(csv.reader(fp,delimiter=';'))
            self.assertEqual(rows[0],HEADER)
            self.assertEqual(rows[1][8],'')
            self.assertTrue(rows[2][8].startswith('-1,'))
            self.assertEqual(rows[3][2],'5')

if __name__=='__main__':unittest.main(verbosity=2)

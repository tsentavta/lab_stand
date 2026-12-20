"""Цифровые отсчёты и однонаправленные пакеты для четырёх индикаторов."""
from dataclasses import dataclass
from datetime import datetime
import csv
import math
from pathlib import Path
import zlib

CHANNELS=('V1','V2','A1','A2')
HEADER=['Время ПК','Номер','Работа','S1','V1, В','V2, В','A1, мА','A2, мА',
        'Uзи, В','U образца, В','Предел V1, В','Предел V2, В','Предел A1, мА','Предел A2, мА']

@dataclass(frozen=True)
class Sample:
    seq:int
    lab:int
    pol:int
    values:tuple
    ranges:tuple
    @property
    def gate(self):
        return self.pol*self.values[0] if self.lab==2 else None
    @property
    def device(self):
        # мА * Ом / 1000 = В. Вклад контактов остаётся в погрешности.
        return self.values[1]-.0005*self.values[2 if self.lab==2 else 3]
    def fields(self,when=None):
        def ru(x):
            return '' if x is None else f'{x:.6f}'.replace('.',',')
        stamp=(when or datetime.now().astimezone()).isoformat(timespec='milliseconds')
        return [stamp,self.seq,self.lab,self.pol if self.lab==2 else '',
                *map(ru,self.values),ru(self.gate),ru(self.device),*self.ranges]

def select(value,previous,upper):
    a=abs(value)
    if not math.isfinite(a) or a>upper:
        raise ValueError(f'Вход вне шкалы ±{upper}')
    # На обратном ходе оставлен запас 10 %, чтобы не менять предел на каждом отсчёте.
    if a>10 or previous==upper and a>9:return upper
    if a>1 or previous>=10 and a>.9:return 10
    return 1

class Meters:
    def __init__(self):
        self.ranges=(1,1,1,1)
        self.seq=0
    def sample(self,lab,pol,inputs):
        if lab not in (1,2,5) or pol not in (-1,1) or len(inputs)!=4:
            raise ValueError('Некорректный режим измерений')
        values=[]; scales=[]
        for i,x in enumerate(inputs):
            voltage=i<2
            limit=select(x,self.ranges[i],30 if voltage else 100)
            if voltage:
                # ADS1115, дифференциальный вход после делителя 1:10.
                step={1:.256,10:1.024,30:4.096}[limit]*10/32768
            else:
                # INA228, код знакового напряжения на 0,5 Ом, пересчёт в мА.
                step=(.16384 if limit==100 else .04096)*1000/(.5*524288)
            value=round(x/step)*step
            values.append(round(value,6))
            scales.append(limit)
        self.ranges=tuple(scales)
        self.seq+=1
        return Sample(self.seq,lab,pol if lab==2 else 0,tuple(values),self.ranges)

def encode(s):
    # Целые мкВ и нА исключают зависимость формата от локали.
    fields=['M1',s.seq,s.lab,s.pol,*[round(x*1e6) for x in s.values],*s.ranges]
    data=','.join(map(str,fields)).encode('ascii')
    return data+b'*'+b'%08X'%zlib.crc32(data)+b'\r\n'

def decode(line):
    if len(line)>180:raise ValueError('Слишком длинная строка')
    body,sep,crc=line.rstrip(b'\r\n').partition(b'*')
    if not sep or crc!=b'%08X'%zlib.crc32(body):
        raise ValueError('Неверная контрольная сумма')
    fields=body.split(b',')
    if len(fields)!=12 or fields[0]!=b'M1':raise ValueError('Формат пакета')
    seq,lab,pol,*data=map(int,fields[1:])
    if seq<1 or lab not in (1,2,5) or pol not in ((-1,1) if lab==2 else (0,)):
        raise ValueError('Параметры режима')
    scales=tuple(data[4:])
    for i,(val,scale) in enumerate(zip(data,scales)):
        if scale not in (1,10,30 if i<2 else 100) or abs(val)>scale*1000000:
            raise ValueError('Неверный диапазон')
    return Sample(seq,lab,pol,tuple(x/1e6 for x in data[:4]),scales)

class Journal:
    def __init__(self,folder,extra=()):
        self.extra=list(extra)
        self.folder=Path(folder)
        self.path=None
        self.count=0
    def append(self,line,extra=()):
        if len(extra)!=len(self.extra):raise ValueError('Проверить поля журнала')
        sample=decode(line)
        if self.path is None:
            self.folder.mkdir(exist_ok=True,parents=True)
            basename=datetime.now().strftime('measure_%Y%m%d_%H%M%S_%f')
            p=self.folder/(basename+'.csv')
            with p.open('x',encoding='utf-8-sig',newline='') as fp:
                csv.writer(fp,delimiter=';').writerow(HEADER+self.extra)
            self.path=p
        with self.path.open('a',encoding='utf-8',newline='') as fp:
            csv.writer(fp,delimiter=';').writerow(sample.fields()+list(extra))
        self.count+=1
        return sample

if __name__=='__main__':
    import sys
    target=Journal(Path(__file__).resolve().parents[1]/'records')
    for line in sys.stdin.buffer:
        try:
            target.append(line)
        except ValueError as exc:
            print('Пакет пропущен.',exc,file=sys.stderr)
        else:
            if target.count==1:print(target.path,flush=True)
    if not target.count:sys.exit('Нет корректных измерений')


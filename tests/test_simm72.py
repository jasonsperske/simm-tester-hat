import csv
import re
import unittest
from pathlib import Path

ROOT = Path('hardware/72')


def rows(name):
    with (ROOT/name).open() as f:
        return list(csv.DictReader(f))


class Simm72(unittest.TestCase):
    def test_footprint(self):
        mod = next((ROOT/'Tester72.pretty').glob('*.kicad_mod')).read_text()
        pads = re.findall(r'\(pad "(\d+)" thru_hole \w+ \(at (\S+) ([^)]+)\)',mod)
        self.assertEqual(len(pads),72)
        for i,(n,x,y) in enumerate(pads):
            self.assertEqual(int(n),i+1)
            self.assertAlmostEqual(float(x),(47.625 if i<36 else -3.175)-1.27*(i%36))
            self.assertEqual(float(y),-1.27 if i%2 else 1.27)
        self.assertEqual(mod.count('(drill 1)'),72)
        self.assertEqual(re.findall(r'np_thru_hole circle \(at (\S+) 0\).*?\(drill ([^)]+)',mod),
                         [('-55.78','2.5'),('0','1.8'),('55.78','1.8')])

    def test_paths(self):
        nets = {(r['ref'],int(r['pin'])):r['net'] for r in rows('connections.csv') if r['ref']!='U7'}
        fpga = {r['net']:r['type'] for r in rows('fpga-pins.csv') if r['net']}
        locate = re.findall(r'LOCATE COMP "(.*?)" SITE "(.*?)"',(ROOT/'constraints/board.lpf').read_text())
        self.assertEqual(len(locate),108)
        self.assertEqual(len(set(ball for _,ball in locate)),108)
        self.assertEqual(len(set(net for net,_ in locate)),108)
        for i,pin in enumerate([2,4,6,8,20,22,24,26,49,51,53,55,57,61,63,65,
                                3,5,7,9,21,23,25,27,50,52,54,56,58,60,62,64,36,37,35,38]):
            net = f'DQ{i}' if i<32 else f'P{i-32}'
            w,r,k = f'U{23+i//8}',f'U{28+i//8}',i%8
            self.assertEqual(nets['J1',pin],net)
            self.assertEqual(nets[w,21-k],net)
            self.assertEqual(nets[r,k+2],net)
            self.assertEqual(nets[w,k+3],'W'+net)
            self.assertEqual(nets[r,18-k],'R'+net)
            self.assertEqual(fpga['W'+net],'output')
            self.assertEqual(fpga['R'+net],'input')
            self.assertEqual(nets[w,22],'WR_OE_N' if i<32 else 'DP_OE_N')
            self.assertEqual(nets[r,1],'RD_OE_N' if i<32 else 'QP_OE_N')
        for pins,net in [([1,39,72],'GND'),([10,30,59],'MOD_5V'),([19,29,67,68,69,70],'')]:
            for pin in pins:
                self.assertEqual(nets['J1',pin],net)
        for group,pins in [('RAS',[44,45,34,33]),('CAS',[40,43,41,42])]:
            for i,pin in enumerate(pins):
                self.assertEqual(nets['J1',pin],f'{group}{i}_N')

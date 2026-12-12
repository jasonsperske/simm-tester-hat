"""Check the socket drawings and compare the KiCad netlist to the intended bus."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / 'hardware'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def socket():
    # Sullins drawing 10492-H: table row 30 and recommended single-row layout.
    lib = (ROOT/'Tester.pretty/PPTC301LFBN-RC.kicad_mod').read_text()
    board = (ROOT/'simm-tester.kicad_pcb').read_text()
    for text in (lib, board):
        pads = re.findall(r'\(pad "(\d+)" thru_hole (\w+) \(at ([\d.]+) 0\) '
                          r'\(size 1.8 1.8\) \(drill 1.02\)', text)
        require(len(pads)==30, 'Expected 30 plated 1.02 mm holes')
        for i,(number,shape,x) in enumerate(pads):
            require(int(number)==i+1 and Decimal(x)==i*Decimal('2.54'), f'Pitch at {number}')
            require(shape==('rect' if not i else 'circle'), 'Pin 1 mark')
        require(Decimal(pads[-1][2])==Decimal('73.66'), 'Span')
        require('(start -1.52 -1.27) (end 75.18 1.27)' in text, 'Body outline')
    return {int(n):net for n, net in re.findall(r'\(pad "(\d+)" .*?\(net \d+ "/([^"]+)"', board)}


def check(xml):
    pads = socket()
    with (ROOT/'connections.csv').open() as f:
        rows = list(csv.DictReader(f))
    nets = {(r['ref'],int(r['pin'])):r['net'] for r in rows}
    require(len(nets)==len(rows)==192, 'Duplicate or missing pins')
    # TI SMMS419C, p.1: DQ1..8 normalized to DQ0..7. Pin 24 isolated.
    expected = ('MOD_5V CAS_N DQ0 A0 A1 DQ1 A2 A3 GND DQ2 A4 A5 DQ3 A6 A7 '
                'DQ4 A8 A9 A10 DQ5 WE_N GND DQ6 PIN24 DQ7 QP RAS_N CASP_N DP MOD_5V')
    for i,net in enumerate(expected.split(),1):
        require(nets['J1',i]==pads[i]==net, f'J1.{i}')
    for chip in ('U1','U2','U3'):
        for pin in [1,2]:
            require(nets[chip,pin]=='V3V3', f'{chip} VCCA or DIR')
        for pin in [23,24]:
            require(nets[chip,pin]=='MOD_5V', f'{chip} VCCB')
        for pin in [11,12,13]:
            require(nets[chip,pin]=='GND', f'{chip} GND')
    for i in range(8):
        dq = f'DQ{i}'
        require(nets['U3',21-i]==nets['U4',2+i]==dq, dq)
        require(nets['U3',3+i]=='W'+dq and nets['U4',18-i]=='R'+dq, 'DQ direction')
    require(nets['U5',4]=='DP' and nets['U6',2]=='QP', 'Parity direction')
    require(nets['R20',1]=='A11' and nets['R20',2]=='PIN24', 'Option link')
    require('(dnp yes)' in (ROOT/'simm-tester.kicad_sch').read_text().split(
        '(property "Reference" "R20"')[0].split('(lib_id')[-1], 'R20 must be DNP')
    require(nets['R19',1]=='DP' and nets['R19',2]=='GND', 'DP bias')
    if xml:
        require(ET.parse(xml).findtext("components/comp[@ref='R19']/value")=='47k 1%',
                'Recheck U5 light-load budget before changing DP bias')
        exported = {(node.get('ref'),int(node.get('pin'))):net.get('name').lstrip('/')
                    for net in ET.parse(xml).findall('nets/net') for node in net.findall('node')}
        require(exported==nets, f'Netlist mismatch: {exported.items() ^ nets.items()}')
    print(f'PASS: J1 hole pattern, bus mapping and {len(nets)} pin records'
          + (' matched to KiCad' if xml else ''))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--xml')
    check(parser.parse_args().xml)

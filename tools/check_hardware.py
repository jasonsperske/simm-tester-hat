"""Check the socket drawings and compare the KiCad netlist to the intended bus."""
import argparse
import csv
from itertools import product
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
    start = board.index('(footprint "Tester:PPTC301LFBN-RC"')
    board = re.sub(r'\s+', ' ', board[start:board.index('\n\t)\n', start)])
    for text in (lib, board):
        pads = re.findall(r'\(pad "(\d+)" thru_hole (\w+) \(at ([\d.]+) 0\) '
                          r'\(size 1.8 1.8\) \(drill 1.02\)', text)
        require(len(pads)==30, 'Expected 30 plated 1.02 mm holes')
        for i,(number,shape,x) in enumerate(pads):
            require(int(number)==i+1 and Decimal(x)==i*Decimal('2.54'), f'Pitch at {number}')
            require(shape==('rect' if not i else 'circle'), 'Pin 1 mark')
        require(Decimal(pads[-1][2])==Decimal('73.66'), 'Span')
        require('(start -1.52 -1.27) (end 75.18 1.27)' in text, 'Body outline')
    return {int(n):net for n, net in re.findall(r'\(pad "(\d+)" .*?\(net \d+ "/?([^"]+)"', board)}


def simm_socket():
    # AMP 87-798 pp. 30 and 32, single-row vertical 643930-1.
    name = 'AMP_643930-1'
    lib = (ROOT/'Tester.pretty'/f'{name}.kicad_mod').read_text()
    pcb = (ROOT/'simm-tester.kicad_pcb').read_text()
    start = pcb.index(f'(footprint "Tester:{name}"')
    board = re.sub(r'\s+', ' ', pcb[start:pcb.index('\n\t)\n',start)])
    for text in (lib, board):
        pads = re.findall(r'\(pad "(\d+)" thru_hole (\w+) \(at ([\d.]+) 0\) '
                          r'\(size 1\.8 1\.8\) \(drill 0\.99\)', text)
        require(len(pads) == 30, 'J4 plated contact count')
        for i,(number,shape,x) in enumerate(pads):
            require(int(number)==i+1 and Decimal(x)==i*Decimal('2.54'), 'J4 contact order')
            require(shape==('rect' if not i else 'circle'), 'J4 pin 1 mark')
        holes = re.findall(r'\(pad "" np_thru_hole circle \(at ([-.\d]+) 0\) '
                           r'\(size [\d.]+ [\d.]+\) \(drill ([\d.]+)\)', text)
        require([(Decimal(x),Decimal(d)) for x,d in holes] ==
                [(Decimal('-9.525'),Decimal('1.60')), (Decimal('83.185'),Decimal('2.39'))],
                'J4 small and large locating holes')
        require('(start -11.43 -3.43) (end 85.09 3.43)' in text, 'J4 body envelope')
    return {int(n):net for n,net in re.findall(r'\(pad "(\d+)" .*?\(net \d+ "/?([^"]+)"',board)}


def pin_id(pin):
    return int(pin) if pin.isdigit() else pin


def check_system(nets):
    with (ROOT/'ecp5-25-cabga256.csv').open() as f:
        device = {r['ball']:r for r in csv.DictReader(f)}
    balls = {f'{r}{c}' for r in 'ABCDEFGHJKLMNPRT' for c in range(1,17)}
    require(device.keys()==balls, 'BGA site coverage')
    mapped = {}
    for site,record in device.items():
        net = nets['U7',site]
        function = record['function']
        if function in ('GND','VCC','VCCAUX') or function.startswith('VCCIO'):
            rail = {'VCC':'V1V1','GND':'GND','VCCAUX':'V2V5'}.get(function,'V3V3')
            require(net==rail, f'{site} {function} supply')
        elif net:
            require(net not in mapped and net not in ('V3V3','GND','V1V1','V2V5','MOD_5V','PI_5V'),
                    f'Unexpected U7 connection {site} {net}')
            mapped[net] = site
    dedicated = dict(TCK='T10',TMS='T11',TDI='R11',TDO='M10',MCLK='N9',
                     PROGRAMN='R9',INITN='T9',DONE='P9',CFG0='N10',CFG1='P10',CFG2='R10',
                     FLASH_CS_N='N8',FLASH_SI='T8',FLASH_SO='T7')
    for net,site in dedicated.items():
        require(mapped.pop(net)==site, f'Configuration pin {net}')
    lpf = (ROOT/'constraints/board.lpf').read_text()
    sites = re.findall(r'LOCATE COMP "(\w+)" SITE "(\w+)";',lpf)
    require(len(sites)==51 and dict(sites)==mapped, 'User pin constraints')
    require('PCLKT' in device[mapped['CLK25']]['alternate'], 'Clock input')
    for net,site in sites:
        require(device[site]['bank'] in '012367', f'Unexpected bank for {net}')
    for j,chip in enumerate(['U1','U2','U3']):
        for i in range(8):
            target = (f'WDQ{i}' if j==2 else
                      'F_'+([f'A{k}' for k in range(12)]+['RAS_N','CAS_N','WE_N','CASP_N'])[8*j+i])
            require(nets[chip,3+i]==target and target in mapped, f'{chip} input {i}')
    require(all(f'RDQ{i}' in mapped for i in range(8)), 'Read bus')
    require(nets['U5',2]=='F_DP' and nets['U6',4]=='F_QP' and
            {'F_DP','F_QP'} <= mapped.keys(), 'FPGA parity')

    def pinout(ref, ordered):
        for i,n in enumerate(ordered.split(),1):
            require(nets[ref,i]==n, f'{ref} pin {i} expected {n}')
    pinout('U8','FLASH_CS_N FLASH_SO WP_N GND FLASH_SI FLASH_CLK HOLD_N V3V3')
    for i,rail in enumerate(['V3V3','V1V1','AUX_RAW']):
        en,pg = ('IO_PG','CORE_AUX_PG') if i else ('PI_5V','IO_PG')
        pinout(f'U{i+9}',f'GND PI_5V {en} GND FB{i} {rail} SW{i} {pg}')
        pinout(f'L{i+1}',f'SW{i} {rail}')
        pinout(f'R{40+2*i}',f'{rail} FB{i}')
        pinout(f'R{41+2*i}',f'FB{i} GND')
    require({k for k,v in nets.items() if v=='PROGRAMN'}=={('U7','R9'),('R24',2)},
            'Avoid falling edges on PROGRAMN during startup')
    pinout('R24','V3V3 PROGRAMN')
    pinout('R46','V3V3 IO_PG')
    pinout('R61','V3V3 CORE_AUX_PG')
    pinout('F1','AUX_RAW V2V5')
    pinout('U12','PI_5V GND SW_EN FAULT_N LIMIT SW_5V')
    pinout('R47','LIMIT GND')
    pinout('R48','SW_5V MOD_5V')
    pinout('U13','GND GND ALERT_N SDA SCL V3V3 GND MOD_5V MOD_5V SW_5V')
    pinout('R52','MOD_5V VSENSE')
    pinout('R53','VSENSE GND')
    require(nets['U14',5]=='VSENSE' and nets['U14',4]=='', 'Supervisor divider or CT')
    with (ROOT/'pi-header.csv').open() as f:
        host = {int(row['physical']):row['signal'] for row in csv.DictReader(f)}
    require({i:n for (ref,i),n in nets.items() if ref=='J2' and n}==host,'Pi map')
    require(nets['J2',16]=='PI_ALLOW' and nets['J2',18]=='PI_RESET_N', 'Host permissions')
    for i,(name,sinks) in enumerate([
            ('CTRL_OE_N',[('U1',22),('U2',22)]),('WR_OE_N',[('U3',22)]),
            ('RD_OE_N',[('U4',1),('U4',19)]),('DP_OE_N',[('U5',1)]),('QP_OE_N',[('U6',1)])]):
        require('RAW_'+name in mapped and nets['U17',2+i]=='RAW_'+name, f'{name} request')
        require(nets['U17',18-i]==name and all(nets[k]==name for k in sinks), f'{name} isolation')
        pinout(f'R{i+1}',f'V3V3 {name}')

    # Exhaust the Boolean permission paths using the actual gate pin nets.
    # "settled" means SENSE has passed threshold for the supervisor delay.
    for done,arm,allow,healthy,settled,io,rails in product([False,True],repeat=7):
        state = dict(DONE=done,ARM=arm,PI_ALLOW=allow,FAULT_N=healthy,
                     IO_PG=io,CORE_AUX_PG=rails,V3V3=True,GND=False)
        def read(chip,pin):
            return state[nets[chip,pin]]
        state[nets['U19',4]] = all(read('U19',p) for p in (1,3,6))
        state[nets['U15',4]] = all(read('U15',p) for p in (1,3,6))
        state[nets['U18',4]] = read('U18',1) and read('U18',2)
        state[nets['U14',1]] = read('U14',3) and settled
        state[nets['U16',4]] = not (read('U16',1) and read('U16',2))
        require(read('U12',3)==(io and rails and done and arm and allow), 'Switch permission')
        blocked = not (io and rails and done and arm and allow and healthy and settled)
        require(read('U17',1)==read('U17',19)==blocked, 'Output gate permission')


def check(xml):
    pads = socket()
    simm = simm_socket()
    with (ROOT/'connections.csv').open() as f:
        rows = list(csv.DictReader(f))
    nets = {(r['ref'],pin_id(r['pin'])):r['net'] for r in rows}
    require(len(nets)==len(rows)==812, 'Duplicate or missing pins')
    # TI SMMS419C, p.1: DQ1..8 normalized to DQ0..7. Pin 24 isolated.
    expected = ('MOD_5V CAS_N DQ0 A0 A1 DQ1 A2 A3 GND DQ2 A4 A5 DQ3 A6 A7 '
                'DQ4 A8 A9 A10 DQ5 WE_N GND DQ6 PIN24 DQ7 QP RAS_N CASP_N DP MOD_5V')
    for i,net in enumerate(expected.split(),1):
        require(nets['J1',i]==pads[i]==nets['J4',i]==simm[i]==net, f'J1/J4 contact {i}')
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
        exported = {}
        names = {}
        for net in ET.parse(xml).findall('nets/net'):
            full = net.get('name')
            name = full.rsplit('/',1)[-1]
            if name.startswith('unconnected-'):
                require(len(net.findall('node'))==1, 'Short at explicit NC')
                name = ''
            else:
                require(name not in names, f'Split net {name}')
                names[name] = full
            for node in net.findall('node'):
                key = (node.get('ref'),pin_id(node.get('pin')))
                require(key not in exported, f'Duplicate node {key}')
                exported[key] = name
        require(exported==nets, f'Netlist mismatch: {exported.items() ^ nets.items()}')
        for i,net in pads.items():
            expected_name = net if net in ('GND','MOD_5V') else '/'+net
            require(names[net]==expected_name, f'J1.{i} sheet scope')
        nets = exported
    check_system(nets)
    print(f'PASS: J1 SIPP and J4 SIMM, FPGA, Pi, 128 power cases and {len(nets)} pin records'
          + (' matched to KiCad' if xml else ''))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--xml')
    check(parser.parse_args().xml)

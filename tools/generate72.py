"""Generate the A4000 interface, draft ECP5 assignments and socket land pattern."""
import csv
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
from interface import generate
from simm_model import model
from system import ENABLES, G, V, P, I, O, S, array

ROOT = Path(__file__).resolve().parents[1] / 'hardware' / '72'
NAME = 'SM1-072-TV99-99_1M'
MOD = 'MOD_5V'
PINS = """
GND DQ0 DQ16 DQ1 DQ17 DQ2 DQ18 DQ3 DQ19 MOD_5V NC A0 A1 A2 A3 A4 A5 A6
NC DQ4 DQ20 DQ5 DQ21 DQ6 DQ22 DQ7 DQ23 A7 NC MOD_5V A8 A9 RAS3_N RAS2_N P2 P0
P1 P3 GND CAS0_N CAS2_N CAS3_N CAS1_N RAS0_N RAS1_N NC WE_N NC DQ8 DQ24 DQ9 DQ25 DQ10 DQ26
DQ11 DQ27 DQ12 DQ28 MOD_5V DQ29 DQ13 DQ30 DQ14 DQ31 DQ15 NC PD1 PD2 PD3 PD4 NC GND
""".split()
DATA = [f'DQ{i}' for i in range(32)] + [f'P{i}' for i in range(4)]
CTRL = [f'A{i}' for i in range(10)] + [f'{s}{i}_N' for s in ('RAS','CAS') for i in range(4)] + ['WE_N']


def socket():
    lib = ROOT/'Tester72.pretty'
    lib.mkdir(exist_ok=True, parents=True)
    (ROOT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Tester72")(type "KiCad")(uri "${KIPRJMOD}/Tester72.pretty")(options "")(descr "72-pin SIMM")))\n')
    mod = [f'(footprint "{NAME}" (layer "F.Cu") (attr through_hole)',
           '(fp_text reference "J1" (at 0 -5) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
           f'(fp_text value "{NAME}" (at 0 5) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
           '(fp_text user "1" (at 47.625 5) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))']
    for layer,margin,width in [('Fab',0,.1),('SilkS',.15,.15),('CrtYd',.505,.05)]:
        x,y = 57.725+margin,3.675+margin
        mod.append(f'(fp_rect (start {-x:.3f} {-y:.3f}) (end {x:.3f} {y:.3f}) (stroke (width {width}) (type default)) (fill none) (layer "F.{layer}"))')
    fit = ['<svg xmlns="http://www.w3.org/2000/svg" width="140mm" height="42mm" viewBox="-70 -17 140 42">',
           '<g font-family="sans-serif" font-size="2.7"><text x="-58" y="-10">E-tec SM1-072-TV99-99/1M  ·  component side  ·  100% scale</text>',
           '<text x="46" y="8">1</text><text x="-50" y="8">72</text>',
           '<text x="-9" y="21">50 mm</text></g>',
           '<g fill="none" stroke="black" stroke-width=".14"><path d="M-25 13v4m0-2h50m0-2v4"/>',
           '<rect x="-57.725" y="-3.675" width="115.45" height="7.35"/>']
    for x,d in [(-55.78,2.5),(0,1.8),(55.78,1.8)]:
        mod.append(f'(pad "" np_thru_hole circle (at {x} 0) (size {d} {d}) (drill {d}) (layers "*.Cu" "*.Mask"))')
        fit.append(f'<circle cx="{x}" cy="0" r="{d/2}"/>')
    with (ROOT/'pinout.csv').open('w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['pin','signal','x_mm','y_mm'])
        for n,signal in enumerate(PINS,1):
            x = round(47.625-1.27*(n-1)-(5.08 if n>36 else 0),3)
            y = 1.27 if n%2 else -1.27
            writer.writerow([n,signal,x,y])
            shape = 'rect' if n==1 else 'circle'
            mod.append(f'(pad "{n}" thru_hole {shape} (at {x} {y}) (size 1.65 1.65) (drill 1) (layers "*.Cu" "*.Mask"))')
            fit.append(f'<circle cx="{x}" cy="{y}" r=".5"/>')
    shapes = ROOT/'Tester72.3dshapes'
    shapes.mkdir(exist_ok=True)
    (shapes/(NAME+'.wrl')).write_text(model(wide=True))
    mod.append('(model "${KIPRJMOD}/Tester72.3dshapes/'+NAME+'.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    (lib/(NAME+'.kicad_mod')).write_text('\n'.join(mod+[')','']))
    (ROOT/'fit.svg').write_text('\n'.join(fit+['</g></svg>','']))


def module72(part,note,signals):
    note(18,18,'01    A4000   /   5 V FPM   /   72 contacts   /   single socket engineering draft')
    pins = [(i,n,S,None if n.startswith(('NC','PD')) else n) for i,n in enumerate(signals,1)]
    part('J1','SIMM72','SM1-072-TV99-99/1M','Tester72:'+NAME,60,30,pins[:36],pins[36:])
    note(20,145,'P0-P3 are raw parity bits. PD1-PD4 isolated.')
    note(20,153,'Check key and pin 1 on a physical sample.')
    note(20,161,'Remove power before inserting a module.')
    note(176,18,'02    Control   /   write   /   readback     •     U17 gates all five active-low enables')
    caps = []
    for j in range(8):
        control = j<3
        bus = CTRL[8*j:8*j+8] if control else DATA[8*(j-3):8*(j-2)]
        bus += [None]*(8-len(bus))
        x,y = (165+88*j,30) if control else (55+88*(j-3),149)
        oe = 'CTRL_OE_N' if control else ('DP_OE_N' if j==7 else 'WR_OE_N')
        prefix = 'F_' if control else 'W'
        left = [(i+3,f'A{i+1}',I,prefix+n if n else G) for i,n in enumerate(bus)]
        left += [(1,'VCCA',P,V),(2,'DIR',I,V),(22,'OE_N',I,oe)]
        right = [(21-i,f'B{i+1}','tri_state',n) for i,n in enumerate(bus)]
        right += [(23,'VCCB',P,MOD),(24,'VCCB',P,MOD)]+[(i,G,P,G) for i in (11,12,13)]
        part(f'U{20+j}','LVC8T245','SN74LVC8T245PWR','Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',x,y,left,right)
        caps.extend([(V,G,'100n'),(MOD,G,'100n')])
        if not control:
            oe = 'QP_OE_N' if j==7 else 'RD_OE_N'
            part(f'U{25+j}','LVC541A','SN74LVC541APWR','Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm',x,190,
                 [(i+2,f'A{i+1}',I,n or G) for i,n in enumerate(bus)] +
                 [(1,'OE1_N',I,oe),(19,'OE2_N',I,oe)],
                 [(18-i,f'Y{i+1}','tri_state','R'+n if n else None) for i,n in enumerate(bus)] +
                 [(20,'VCC',P,V),(10,G,P,G)])
            caps.append((V,G,'100n'))
    array(part,'R',1,[(V,n,'2k2') for n in ENABLES],163,71,5,59)
    array(part,'R',6,[(MOD,n,'10k') for n in CTRL[10:]],163,82,5,59)
    array(part,'C',100,caps+[(MOD,G,'10u')],161,105,6,50)
    note(18,301,'03    Weak pulldowns for undriven data and optional parity inputs')
    array(part,'R',100,[(n,G,'10k') for n in DATA],44,248,8,54)


if __name__ == '__main__':
    socket()
    (ROOT/'constraints').mkdir(exist_ok=True)
    io = [('F_'+n,O) for n in CTRL]+[('W'+n,O) for n in DATA]+[('R'+n,I) for n in DATA]
    generate(ROOT,lambda name: str(uuid5(NAMESPACE_URL,'simm-tester-hat/72/'+name)),PINS,module72,io)

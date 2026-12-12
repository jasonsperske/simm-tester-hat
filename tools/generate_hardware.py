"""Generate the interface sheet and preliminary board. No fabrication outputs."""
from interface import generate
from socket30 import NAME, footprint
import csv
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

root = Path(__file__).resolve().parents[1] / "hardware"
pins = list(csv.DictReader((root / "simm-pinout.csv").read_text().splitlines()))
assert [int(p["pin"]) for p in pins] == list(range(1, 31))
assert len({p["signal"] for p in pins}) == 28


def uid(name):
    return str(uuid5(NAMESPACE_URL, "simm-tester-hat/" + name))


def output(ext, lines):
    (root / ("simm-tester.kicad_" + ext)).write_text("\n".join(lines + [")", ""]))


pcb = ['(kicad_pcb (version 20240108) (generator "simm_plan")',
       '(general (thickness 1.6)) (paper "A4")',
       '(layers (0 "F.Cu" signal) (1 "In1.Cu" power) (2 "In2.Cu" power) (31 "B.Cu" signal)',
       '(36 "B.SilkS" user "b.silkscreen") (37 "F.SilkS" user "f.silkscreen")',
       '(40 "Dwgs.User" user "user drawings") (44 "Edge.Cuts" user))',
       '(setup (pad_to_mask_clearance 0)) (net 0 "")',
       '(gr_rect (start 90 60) (end 190 135) (stroke (width 0.1) (type default)) (fill none) (layer "Edge.Cuts"))']
for x, y, w, h, label in [
    (3, 10, 94, 9, "SIPP candidate / SIMM adapter"),
    (3, 21, 30, 11, "Address + control"),
    (35, 21, 30, 11, "DQ0-7 + DP / QP"),
    (67, 21, 30, 11, "5 V switch + sense"),
    (3, 34, 24, 23, "FPGA rails"),
    (29, 34, 36, 23, "ECP5-25F"),
    (67, 34, 30, 10, "Clock + flash"),
    (67, 46, 30, 11, "JTAG + probes"),
    (3, 59, 62, 10, "Pi 40-pin header   |   location TBD"),
    (67, 59, 30, 10, "ID + host I/O")]:
    x, y = x + 90, y + 60
    pcb.append(f'(gr_rect (start {x} {y}) (end {x+w} {y+h}) (stroke (width 0.2) (type default)) (fill none) (layer "Dwgs.User"))')
    pcb.append(f'(gr_text "{label}" (at {x+w/2} {y+h/2}) (layer "Dwgs.User") (effects (font (size 1 1) (thickness 0.16))))')
pcb.append('(gr_text "REV A   /   CONCEPT ONLY   /   UNROUTED" (at 140 132) (layer "Dwgs.User") (effects (font (size 1.1 1.1) (thickness 0.2))))')

lib = root / 'Tester.pretty'
lib.mkdir(exist_ok=True)
(lib / (NAME+'.kicad_mod')).write_text(footprint()+'\n')
(root/'fp-lib-table').write_text(
    '(fp_lib_table (version 7)\n'
    '  (lib (name "Tester")(type "KiCad")(uri "${KIPRJMOD}/Tester.pretty")(options "")(descr "Module socket"))\n)\n')
signals = [p['signal'].replace('+5V', 'MOD_5V') for p in pins]
signals = [n[1:]+'_N' if n.startswith('/') else n for n in signals]
signals[23] = 'PIN24'
board_nets = {n: f'(net {i} "{n if n in ("GND","MOD_5V") else "/"+n}")' for i,n in enumerate(dict.fromkeys(signals),1)}
pcb.extend(board_nets.values())
pcb.append(footprint([board_nets[n] for n in signals]))
output('pcb',pcb)

generate(root, uid, signals)

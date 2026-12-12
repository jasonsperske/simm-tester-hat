"""Generate planning drawings only. No footprints or manufacturing outputs."""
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
    (3, 3, 94, 16, "30-pin SIMM / SIPP   |   one module"),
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
pcb.append('(gr_text "REV A   /   CONCEPT ONLY   /   NO FOOTPRINTS OR ROUTING" (at 140 132) (layer "Dwgs.User") (effects (font (size 1.1 1.1) (thickness 0.2))))')
output("pcb", pcb)

font = '(effects (font (size 1.27 1.27)))'
sch = ['(kicad_sch (version 20231120) (generator "simm_plan")',
       f'(uuid "{uid("sheet")}") (paper "A4")',
       '(title_block (title "SIMM / SIPP - logical socket interface only") (rev "A draft"))',
       '(lib_symbols (symbol "Tester:Module30" (in_bom no) (on_board no)',
       f'(property "Reference" "J" (at 0 41.91 0) {font})',
       f'(property "Value" "Module30" (at 0 -41.91 0) {font})',
       '(symbol "Module30_1_1" (rectangle (start -10.16 39.37) (end 10.16 -39.37) (stroke (width 0.254) (type default)) (fill (type background)))']
for i, pin in enumerate(pins):
    sch.append(f'(pin passive line (at 15.24 {36.83-i*2.54:.2f} 180) (length 5.08) (name "{pin["signal"]}" {font}) (number "{i+1}" {font}))')
sch.extend([')))',
            f'(symbol (lib_id "Tester:Module30") (at 76.2 100.33 0) (unit 1) (in_bom no) (on_board no) (uuid "{uid("J1")}")',
            f'(property "Reference" "J1" (at 76.2 58.42 0) {font})',
            f'(property "Value" "Module30" (at 76.2 142.24 0) {font})'])
for pin in pins:
    sch.append(f'(pin "{pin["pin"]}" (uuid "{uid(pin["pin"])}"))')
sch.append(f'(instances (project "simm-tester" (path "/{uid("sheet")}" (reference "J1") (unit 1)))))')
for i, line in enumerate([
    "REV A   /   LOGICAL INTERFACE   /   DO NOT FABRICATE",
    "Pin numbering provisional. Verify against module and socket drawings.",
    "J1 represents one module. Physical socket arrangement is undecided.",
    "A0-A11, /RAS, /CAS, /WE and /CASP   ->   module",
    "DQ0-DQ7   <->   module via direction-controlled translator",
    "DP   ->   module parity input     |     QP   ->   FPGA parity readback",
    "+5V denotes the switched module rail. Keep separate from Pi supply.",
    "Open pins are deliberate pending electrical review."]):
    sch.append(f'(text "{line}" (exclude_from_sim no) (at 120.65 {63.5+i*8.89:.2f} 0) (effects (font (size 1.5 1.5)) (justify left bottom)) (uuid "{uid(line)}"))')
sch.append('(sheet_instances (path "/" (page "1")))')
output("sch", sch)

symbol = "\n".join(sch[3:sch.index(")))")+1]).removeprefix("(lib_symbols ")[:-1]
symbol = symbol.replace('"Tester:Module30"', '"Module30"')
(root / "Tester.kicad_sym").write_text(
    '(kicad_symbol_lib (version 20231120) (generator "simm_plan")\n' + symbol + ')\n')
(root / "sym-lib-table").write_text(
    '(sym_lib_table (version 7)\n'
    '  (lib (name "Tester")(type "KiCad")(uri "${KIPRJMOD}/Tester.kicad_sym")(options "")(descr "Provisional logical symbols"))\n)\n')

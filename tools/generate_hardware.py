"""Generate the schematics and socket library, preserving PCB edits. No fabrication outputs."""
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


lib = root / 'Tester.pretty'
lib.mkdir(exist_ok=True)
(lib / (NAME+'.kicad_mod')).write_text(footprint()+'\n')
(root/'fp-lib-table').write_text(
    '(fp_lib_table (version 7)\n'
    '  (lib (name "Tester")(type "KiCad")(uri "${KIPRJMOD}/Tester.pretty")(options "")(descr "Module socket"))\n)\n')
signals = [p['signal'].replace('+5V', 'MOD_5V') for p in pins]
signals = [n[1:]+'_N' if n.startswith('/') else n for n in signals]
signals[23] = 'PIN24'
generate(root, uid, signals)

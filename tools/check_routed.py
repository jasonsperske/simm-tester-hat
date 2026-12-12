"""Audit actual ECP5 I/O buffers after nextpnr packing and placement."""
import csv
import json
from pathlib import Path
import re

top = json.loads(Path("build/routed.json").read_text())["modules"]["top"]
lpf = Path("hardware/constraints/board.lpf").read_text()
sites = dict(re.findall(r'LOCATE COMP "(\w+)" SITE "(\w+)"', lpf))
with open("hardware/fpga-pins.csv") as source:
    pins = {row["ball"]: row for row in csv.DictReader(source)}
buffers = {tuple(c["connections"]["B"]): c for c in top["cells"].values()
           if c["type"] == "TRELLIS_IO"}
if len(buffers) != 51 or sites.keys() != top["ports"].keys():
    raise ValueError("Board ports, buffers and constraints disagree")
for name, ball in sites.items():
    io = buffers[tuple(top["ports"][name]["bits"])]
    attrs = io["attributes"]
    pin = pins[ball]
    if (pin["net"] != name or attrs["LOC"] != ball or not attrs["NEXTPNR_BEL"]
            or attrs["IO_TYPE"] != "LVCMOS33"):
        raise ValueError(f"Unexpected I/O assignment for {name} at {ball}")
    direction = "OUTPUT" if pin["type"] == "tri_state" else pin["type"].upper()
    if io["parameters"]["DIR"] != direction:
        raise ValueError(f"Wrong direction on {name}")
    if name == "PI_MISO" and not any(isinstance(bit, int) for bit in io["connections"]["T"]):
        raise ValueError("MISO has no dynamic tri-state control")
print("PASS: 51 placed ECP5 buffers, pin directions and MISO output enable")

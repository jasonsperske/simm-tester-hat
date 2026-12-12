"""Compare schematic pin identifiers against installed KiCad footprint pads."""
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from collections import defaultdict

from check_hardware import ROOT, require


def check_pads(xml, libraries):
    schematic = ET.parse(xml)
    pins = defaultdict(set)
    for node in schematic.findall('nets/net/node'):
        pins[node.get('ref')].add(node.get('pin'))
    for comp in schematic.findall('components/comp'):
        ref = comp.get('ref')
        lib, name = comp.findtext('footprint').split(':')
        base = {'Tester': ROOT, 'Tester72': ROOT/'72'}.get(lib, libraries)
        path = base / (lib+'.pretty') / (name+'.kicad_mod')
        pads = set(re.findall(r'\(pad "([^"]+)"', path.read_text()))
        require(pads == pins[ref], f'{ref} {name}: pad mismatch {pads ^ pins[ref]}')
    print(f'PASS: footprint pad identifiers match all {len(pins)} schematic components')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xml')
    parser.add_argument('libraries',type=Path)
    args = parser.parse_args()
    check_pads(args.xml,args.libraries)

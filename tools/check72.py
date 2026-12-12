"""Cross-check the actual KiCad export, including all socket and FPGA endpoints."""
import csv
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path('hardware/72')
with (root/'connections.csv').open() as f:
    expected = {(r['ref'],r['pin']):r['net'] for r in csv.DictReader(f)}
with (root/'bom.csv').open() as f:
    bom = {r['ref']:(r['value'],r['footprint']) for r in csv.DictReader(f)}
sheet = ET.parse('build/interface72.xml')
actual = {}
for net in sheet.findall('nets/net'):
    name = net.get('name').split('/')[-1]
    for node in net.findall('node'):
        key = node.get('ref'),node.get('pin')
        assert key not in actual
        actual[key] = '' if name.startswith('unconnected-') else name
assert actual == expected, sorted(set(actual.items()) ^ set(expected.items()))[:8]
assert bom == {c.get('ref'):(c.findtext('value'),c.findtext('footprint'))
               for c in sheet.findall('components/comp')}
print(f'PASS: {len(actual)} schematic pins and {len(bom)} BOM entries')

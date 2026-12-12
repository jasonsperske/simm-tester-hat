"""Create a self-contained Pages artifact from the tracked board and controller."""
import csv
import json
import math
from pathlib import Path
import re
import shutil
import subprocess

hw = Path('hardware')
build = Path('build')
out = build / 'pages'
out.mkdir(exist_ok=True, parents=True)
header = Path('site/header.inc').read_text().strip()
for asset in Path('site').iterdir():
    if asset.suffix == '.html':
        # Keep local hash navigation on the site root so changing tabs retains bench state.
        bar = header.replace('index.html#', '#') if asset.name == 'index.html' else header
        current = '#bench' if asset.name == 'index.html' else 'a4000.html'
        bar = bar.replace(f'<a href="{current}"', f'<a class="active" aria-current="page" href="{current}"')
        (out/asset.name).write_text(asset.read_text().replace('<!-- shared header -->', bar))
    elif asset.is_file() and asset.suffix != '.inc':
        shutil.copy(asset, out)
for asset in ('board.png','angled.png','fit.svg','schematic.pdf','layers.pdf','plane-drop.csv'):
    shutil.copy(hw / asset, out)

def table(name):
    with (hw / name).open() as f:
        return list(csv.DictReader(f))

def get(pattern, text):
    return re.search(pattern, text).group(1)

types = dict(J='Connectors', U='ICs', R='Resistors', C='Capacitors',
             L='Inductors', F='Ferrite beads', Y='Oscillators')
parts, pads = [], {}
connections = {(r['ref'],r['pin']):r['net'] for r in table('connections.csv')}
pcb = (hw/'simm-tester.kicad_pcb').read_text()
for chunk in pcb.split('\n\t(footprint "')[1:]:
    chunk = chunk.split('\n\t)\n')[0]
    ref = get(r'\(property "Reference" "([^"]+)"', chunk)
    if ref.startswith('H'):
        continue
    value = get(r'\(property "Value" "([^"]+)"', chunk)
    side = 'Top' if get(r'\(layer "(.*?)"', chunk)=='F.Cu' else 'Bottom'
    fp = chunk.split('"')[0]
    x,y,*deg = map(float,get(r'\(at ([^)]+)\)',chunk).split())
    angle = math.radians(deg[0] if deg else 0)
    dnp = bool(re.search(r'\(attr [^)]*\bdnp\b',chunk))
    parts.append(dict(ref=ref, value=value, category=types[ref[0]], footprint=fp,
                      side=side, fit='DNP' if dnp else 'Fit'))
    for pad in chunk.split('\n\t\t(pad "')[1:]:
        num = pad.split('"')[0]
        if not num:
            continue
        net = get(r'\(net \d+ "([^"]+)"',pad).split('/')[-1]
        if net.startswith('unconnected-'):
            net = ''
        assert net == connections[ref,num], (ref,num,net)
        dx,dy = list(map(float,get(r'\(at ([^)]+)\)',pad).split()))[:2]
        pads[ref+'.'+num] = [net,round(x-90+dx*math.cos(angle)+dy*math.sin(angle),3),
                            round(y-48+dy*math.cos(angle)-dx*math.sin(angle),3)]
assert len(pads)==len(connections) and {p['ref'] for p in parts}=={r for r,_ in connections}
assert [p['ref'] for p in parts if p['fit']=='DNP']==['R20']
parts.sort(key=lambda p: ('JUYFLCR'.index(p['ref'][0]),int(p['ref'][1:])))
with (out/'bom.csv').open('w',newline='') as f:
    writer = csv.DictWriter(f,fieldnames=parts[0].keys())
    writer.writeheader()
    writer.writerows(parts)

trace = build/'site_tb'
subprocess.run(['iverilog','-g2012','-s','site_tb','-o',trace,
                hw/'rtl/dram_controller.v','tests/site_tb.sv'],check=True)
frames = {mode:[] for mode in ('Read','Write','Refresh','Idle')}
for line in subprocess.check_output(['vvp',trace],text=True).splitlines():
    if re.fullmatch(r'[0-3] [01]{5} \d+',line):
        mode,bits,addr = line.split()
        frames[list(frames)[int(mode)]].append([*map(int,bits), int(addr)])
assert all(len(rows)==24 for rows in frames.values())
assert sum(not row[1] for row in frames['Read']) == 6
assert all(row[1] for row in frames['Refresh']) and any(not row[0] for row in frames['Refresh'])
drops = {r['rail']:float(r['max_drop_mV_18um'])/float(r['current_A'])
         for r in table('plane-drop.csv') if r['grid_mm']=='0.125'}
data = dict(parts=parts, pads=pads, frames=frames, drops=drops)
(out/'board-data.js').write_text('const board = '+json.dumps(data,separators=(',',':'))+';\n')
print(f"Built {out} with {len(parts)} placements, {len(pads)} pads and four RTL captures")

# Capture the same transactions checked by the self-testing memory model.
variant = hw/'72'
for asset in ('fit.svg','schematic.pdf','pinout.csv','bom.csv','layers.pdf','board.png','angled.png','underside.png'):
    shutil.copy(variant/asset, out/('72-'+asset))
trace72 = build/'site72_tb'
subprocess.run(['iverilog','-g2012','-s','simm72_tb','-o',trace72,
                hw/'rtl/dram_controller.v',hw/'rtl/simm72.v','tests/simm72_tb.sv'],check=True)
cycles = {}
for line in subprocess.check_output(['vvp',trace72,'+trace'],text=True).splitlines():
    if line.startswith('T '):
        _,wr,rank,parity,mask,*fields,word = line.split()
        cycles.setdefault('-'.join([wr,rank,parity,mask]),[]).append(
            [*map(int,fields),None if 'x' in word else int(word,16)])
assert len(cycles)==120 and all(len(c)==10 for c in cycles.values())
pins = [p['signal'] for p in table('72/pinout.csv')]
assert len(pins)==72
(out/'cycles.js').write_text('const simm = '+json.dumps(dict(cycles=cycles,pins=pins),separators=(',',':'))+';\n')

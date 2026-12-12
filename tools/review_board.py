"""Audit routed geometry with KiCad 9 pcbnew, no changes to the PCB."""
from collections import defaultdict
import math
from pathlib import Path
import pcbnew as p

board = p.LoadBoard('hardware/simm-tester.kicad_pcb')
footprints = {f.GetReference(): f for f in board.GetFootprints()}
outline = board.GetBoardEdgesBoundingBox()
# Retain the original layout datum, 12 mm below the extended upper edge.
origin = outline.GetCenter()
origin.y += 6000000
mm = p.ToMM


def local(point):
    return round(mm(point.x-origin.x)+50, 4), round(mm(point.y-origin.y)+37.5, 4)


assert abs(mm(outline.GetWidth())-100) < .11 and abs(mm(outline.GetHeight())-87) < .11
holes = [(3.5,22.5), (61.5,22.5), (3.5,71.5), (61.5,71.5)]
gaps = []
for n, center in enumerate(holes, 1):
    hole = footprints[f'H{n}']
    assert local(hole.GetPosition()) == center
    assert mm(list(hole.Pads())[0].GetDrillSize().x) == 2.7
    x,y = center
    for name, part in footprints.items():
        if name.startswith('H'):
            continue
        bounds = part.GetBoundingBox(False, False)
        left, top = local(bounds.GetOrigin())
        right, bottom = local(bounds.GetEnd())
        # Conservative rectangular footprint envelope vs a 6 mm washer.
        gap = math.hypot(max(0, left-x, x-right), max(0, top-y, y-bottom))-3
        gaps.append((round(gap,3), hole.GetReference(), name))

for number in range(1,31):
    a, b = [footprints[ref].FindPadByNumber(str(number)) for ref in ('J1','J4')]
    x = round(13.17+2.54*(number-1),2)
    assert local(a.GetPosition()) == (x,5.5) and local(b.GetPosition()) == (x,-6.5)
    assert a.GetNetname() and a.GetNetCode()==b.GetNetCode()
    if number not in (1,9,22,30):
        assert any(t.GetLayer()==p.B_Cu and t.GetNetCode()==a.GetNetCode()
                   and abs(mm(t.GetLength())-12)<.001 and t.GetStart().y==a.GetPosition().y
                   and t.GetEnd().y==b.GetPosition().y and abs(t.GetStart().x-a.GetPosition().x)<=50000
                   for t in board.GetTracks()), f'Missing SIMM link at {number}'
print('PASS: 30 shared contacts, 26 straight signal links, two supplies and two returns')
header = footprints['J2']
assert header.IsFlipped() and len(list(header.Pads())) == 40
for number in range(1,41):
    pos = local(header.FindPadByNumber(str(number)).GetPosition())
    target = (round(56.63 - 2.54*((number-1)//2), 2), 70.23 if number%2 else 72.77)
    assert pos == target, (number, pos, target)
print("Minimum 6 mm washer envelope gap (mm), hole, part:", min(gaps))
assert min(gaps)[0] + .5 >= .45  # 5 mm maximum insulating hardware

signals = 'CLK25 PI_SCLK F_RAS_N F_CAS_N F_CASP_N F_WE_N RAS_N CAS_N CASP_N WE_N MCLK FLASH_CLK'.split()
lengths = defaultdict(float)
vias = defaultdict(int)
refs = defaultdict(set)
void = defaultdict(float)
zones = list(board.Zones())
for item in board.GetTracks():
    net = item.GetNetname().split('/')[-1]
    if isinstance(item,p.PCB_VIA):
        vias[net] += 1
        continue
    distance = mm(item.GetLength())
    lengths[net] += distance
    if net not in signals:
        continue
    # Sample centreline against actual filled copper, including antipads.
    layer = p.In1_Cu if item.GetLayer()==p.F_Cu else p.In2_Cu
    samples = math.ceil(distance/.05)
    a,b = item.GetStart(), item.GetEnd()
    for i in range(samples):
        t = (i+.5)/samples
        point = p.VECTOR2I(round(a.x+t*(b.x-a.x)),round(a.y+t*(b.y-a.y)))
        for zone in zones:
            if zone.GetLayer() == layer and zone.HitTestFilledArea(layer,point):
                refs[net].add(zone.GetNetname().split('/')[-1])
                break
        else:
            void[net] += distance/samples

rows = ['net,trace_mm,vias,adjacent_copper,uncovered_mm']
for net in signals:
    rows.append(f'{net},{lengths[net]:.2f},{vias[net]},{" ".join(sorted(refs[net]))},{void[net]:.2f}')
print('\n'.join(rows))
Path('build/critical.csv').write_text('\n'.join(rows)+'\n')
assert refs['PI_SCLK'] == {'GND','V3V3'} and refs['RAS_N'] == {'GND','MOD_5V'}
for net in ('CLK25', 'F_RAS_N', 'F_WE_N', 'FLASH_CLK'):
    assert refs[net] == {'GND'} and not vias[net] and not void[net]
assert all(lengths[net] > 0 for net in signals)

# Mechanical fit drawing in true mm. Top view with underside parts projected.
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="140mm" height="118mm" viewBox="-30 -21 140 118">',
       '<rect x="-30" y="-21" width="140" height="118" fill="white"/>',
       '<g fill="none" stroke="#18334b" stroke-width=".18">',
       '<rect x="-20" y="19" width="85" height="56" rx="3" fill="#e0f3fa" stroke="#007a99" stroke-dasharray="1 1"/>',
       '<rect y="-12" width="100" height="87" stroke-width=".32"/>']
for x,y in holes:
    svg.append(f'<circle cx="{x}" cy="{y}" r="2.5" stroke="#c35620"/>')
    svg.append(f'<circle cx="{x}" cy="{y}" r="1.35" fill="white"/>')
for ref, part in sorted(footprints.items()):
    if part.IsFlipped() or ref in ('J1','J4'):
        box = part.GetBoundingBox(False, False)
        x,y = local(box.GetOrigin())
        svg.append(f'<rect x="{x}" y="{y}" width="{mm(box.GetWidth()):g}" height="{mm(box.GetHeight()):g}" fill="#c1d9e5"/>')
        for pad in part.Pads():
            drill = mm(pad.GetDrillSize().x)
            if drill:
                x,y = local(pad.GetPosition())
                color = '#c35620' if pad.GetNumber() == '1' else 'white'
                svg.append(f'<circle cx="{x}" cy="{y}" r="{drill/2}" fill="{color}"/>')
svg += ['<path d="M0 92h50 M0 90v4 M50 90v4" stroke-width=".32"/>','</g>',
        '<g font-family="sans-serif" font-size="2.4" fill="#18334b">']
for x,y,label in [(-20,-15,'SIMM TESTER   /   REV A     •     MECHANICAL CHECK     •     TOP VIEW'),
                  (13,1,'J4   /   SIMM edge'),(13,12,'J1   /   SIPP posts'),(7,66,'J2   /   underside'),(53,66,'Pin 1'),
                  (-20,16,'Pi outline'),(68,39,'35 mm overhang'),(1,17,'31 mm overhang'),
                  (-20,81,'Blue • nominal Pi and underside parts     Orange • 5 mm hardware and pin 1'),
                  (-20,86,'Print at 100% and verify scale. No connector or cooler height check.'),
                  (53,93,'50 mm')]:
    svg.append(f'<text x="{x}" y="{y}">{label}</text>')
Path('build/fit.svg').write_text('\n'.join(svg + ['</g></svg>'])+'\n')

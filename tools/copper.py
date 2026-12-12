"""Import routing coordinates (tenths of mm), fill the copper and save a candidate board."""
from pathlib import Path
from shutil import copyfile
import pcbnew as p
from refine import extensions, refine

root=Path('hardware')
copyfile(root/'simm-tester.kicad_pro','build/layout.kicad_pro')
board=p.LoadBoard('build/layout.kicad_pcb')
nets={str(name).split('/')[-1]:n for name,n in board.GetNetsByName().items()}
def at(x,y):
    return p.VECTOR2I(90000000+int(x)*100000,60000000+int(y)*100000)


# Replace the automatic shunt routing with two pad-side sense traces.
# Guard the placement-specific edits so a changed route requires review.
routes=Path('build/routes.txt').read_text().splitlines()
for segment in (
    'MOD_5V track 0 0.13 920 172 920 183',
    'MOD_5V via 920 183',
    'SW_5V track 0 0.38 850 160 927 160',
    'SW_5V track 0 0.38 927 160 930 163',
    'SW_5V track 0 0.38 930 163 930 172',
):
    routes.remove(segment)

routes.extend("""MOD_5V track 0 0.13 863 100 894 131
MOD_5V track 0 0.13 894 131 894 140
MOD_5V track 0 0.13 894 140 910 156
MOD_5V track 0 0.13 910 156 919 156
MOD_5V track 0 0.13 919 156 925 162
MOD_5V track 0 0.13 925 162 925 172
SW_5V track 0 0.13 856 160 884 188
SW_5V track 0 0.13 884 188 925 188
SW_5V track 0 0.13 925 188 930 183
SW_5V track 0 0.13 930 183 930 172
MOD_5V track 0 0.38 840 100 840 90
MOD_5V via 840 90
MOD_5V track 0 0.38 860 100 860 90
MOD_5V via 860 90
PI_5V track 0 0.38 834 221 834 213
PI_5V via 834 213""".splitlines())

refine(routes)

# The additional SIMM row is exactly 12 mm above J1. Power and ground
# use the through pads and planes. Escape past the existing socket fanout.
for pin in range(1,31):
    pad = board.FindFootprintByReference("J4").FindPadByNumber(str(pin))
    other = board.FindFootprintByReference("J1").FindPadByNumber(str(pin))
    assert pad.GetNetCode() == other.GetNetCode()
    name = pad.GetNetname().split('/')[-1]
    if name in ("GND", "MOD_5V"):
        continue
    x = round((pad.GetPosition().x-90000000)/100000)
    routes.append(f"{name} track 1 0.15 {x} 55 {x} -65")

for line in routes:
    name,kind,*args=line.split()
    if kind=='via':
        item=p.PCB_VIA(board)
        item.SetPosition(at(*args))
        item.SetWidth(450000)
        item.SetDrill(200000)
        item.SetLayerPair(p.F_Cu,p.B_Cu)
    else:
        layer,width,x,y,u,v=args
        item=p.PCB_TRACK(board)
        item.SetStart(at(x,y))
        item.SetEnd(at(u,v))
        item.SetWidth(round(float(width)*1e6))
        item.SetLayer(p.F_Cu if layer=="0" else p.B_Cu)
    item.SetNet(nets[name])
    board.Add(item)


for i,line in enumerate(['GND 0 -120 1000 750']+Path('tools/planes.txt').read_text().splitlines()+extensions+['MOD_5V 0 -120 1000 10']):
    name,x,y,u,v=line.split()
    zone=p.ZONE(board)
    zone.SetNet(nets[name])
    zone.SetLayer(p.In1_Cu if name=='GND' else p.In2_Cu)
    zone.SetAssignedPriority(i)
    zone.SetLocalClearance(160000)
    zone.SetMinThickness(150000)
    zone.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
    zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
    polygon=p.VECTOR_VECTOR2I()
    for vertex in [at(x,y),at(u,y),at(u,v),at(x,v)]: polygon.append(vertex)
    zone.AddPolygon(polygon)
    board.Add(zone)
board.BuildConnectivity()
filler=p.ZONE_FILLER(board)
assert filler.Fill(board.Zones())
p.SaveBoard('build/copper.kicad_pcb',board,True)
copyfile(root/'simm-tester.kicad_pro','build/copper.kicad_pro')

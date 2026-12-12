"""Import the wide router result into a separate six-layer KiCad project."""
from pathlib import Path
from shutil import copyfile
import pcbnew as p
from refine72 import refine

root=Path('hardware/72')
out=Path('build/candidate72')
out.mkdir(exist_ok=True)
for file in [*root.glob('*.kicad_sch'),*root.glob('*.kicad_pro'),*root.glob('*.kicad_sym'),
             root/'sym-lib-table',root/'fp-lib-table']:
    copyfile(file,out/file.name)
for lib in ('Tester72.pretty','Tester72.3dshapes'):
    dest=out/lib
    dest.mkdir(exist_ok=True)
    for file in (root/lib).iterdir():
        copyfile(file,dest/file.name)
board=p.LoadBoard('build/layout72.kicad_pcb')
board.SetCopperLayerCount(6)
nets={str(name).split('/')[-1]:n for name,n in board.GetNetsByName().items()}

def at(x,y):
    return p.VECTOR2I(76000000+int(x)*100000,31000000+int(y)*100000)

routes=Path('build/paths72.txt').read_text().splitlines()
refine(routes)
# Some reserved escapes end up wholly on one layer. Omit unused drills.
layers={}
for line in routes:
    name,kind,*args=line.split()
    if kind=='via':
        layers[(name,*map(int,args))]=set()
for line in routes:
    name,kind,*args=line.split()
    if kind=='track':
        layer,width,*coords=args
        x,y,u,v=map(int,coords)
        steps=max(abs(u-x),abs(v-y))
        for i in range(steps+1):
            key=(name,x+i*(u-x)//steps,y+i*(v-y)//steps)
            if key in layers:
                layers[key].add(layer)
for line in routes:
    name,kind,*args=line.split()
    if kind=='via':
        if name not in {'V1V1','V3V3','GND','PI_5V','MOD_5V'} and len(layers[(name,*map(int,args))])<2:
            continue
        item=p.PCB_VIA(board)
        item.SetPosition(at(*args))
        item.SetWidth(400000)
        item.SetDrill(200000)
        item.SetLayerPair(p.F_Cu,p.B_Cu)
    else:
        layer,width,x,y,u,v=args
        item=p.PCB_TRACK(board)
        item.SetStart(at(x,y))
        item.SetEnd(at(u,v))
        item.SetWidth(round(float(width)*1e6))
        item.SetLayer([p.F_Cu,p.B_Cu,p.In2_Cu,p.In3_Cu][int(layer)])
    item.SetNet(nets[name])
    board.Add(item)


planes=Path('tools/planes72.txt').read_text().splitlines()
for i,line in enumerate(['GND 0 0 1280 1040']+planes):
    name,x,y,u,v=line.split()
    zone=p.ZONE(board)
    zone.SetNet(nets[name])
    zone.SetLayer(p.In1_Cu if name=='GND' else p.In4_Cu)
    zone.SetAssignedPriority(i)
    zone.SetLocalClearance(130000)
    zone.SetMinThickness(130000)
    zone.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
    zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
    polygon=p.VECTOR_VECTOR2I()
    for vertex in [at(x,y),at(u,y),at(u,v),at(x,v)]: polygon.append(vertex)
    zone.AddPolygon(polygon)
    board.Add(zone)
board.BuildConnectivity()
filler=p.ZONE_FILLER(board)
assert filler.Fill(board.Zones())
p.SaveBoard(str(out/'simm-tester.kicad_pcb'),board,True)

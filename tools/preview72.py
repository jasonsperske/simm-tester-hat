"""Build an unrouted KiCad render scene from the 72-pin netlist."""
import os
from pathlib import Path
from xml.etree import ElementTree as ET
import pcbnew as p
from simm_model import model

root = Path('hardware/72')
libs = Path(os.environ['KICAD_FOOTPRINT_DIR'])
tree = ET.parse('build/interface72.xml')
base = p.LoadBoard('hardware/simm-tester.kicad_pcb')
board = p.BOARD()
board.SetCopperLayerCount(4)
mm = p.FromMM

def point(x,y):
    return p.VECTOR2I(mm(x+90),mm(y+60))

# Reuse the common Pi, power and FPGA subassemblies as placement anchors.
positions = {'J1':(50,-22,0),'C121':(108,-15,90)}
for i in range(8):
    x=-6+16*i
    positions[f'U{20+i}']=(x,-7,90)
    start=100+2*i+max(0,i-3)
    positions[f'C{start}']=(x-5,-13,0)
    positions[f'C{start+1}']=(x+5,-13,0)
    if i>=3:
        x=24+(i-3)*13.5
        positions[f'U{25+i}']=(x,7,-90)
        positions[f'C{start+2}']=(x+2,13,0)
for i in range(9):
    positions[f'R{6+i}']=(3+i*4,-15.5,0)
for i in range(36):
    positions[f'R{100+i}']=(24+4*(i%18),-.9+1.8*(i//18),0)
for i in range(5):
    positions[f'R{1+i}']=(0+4*i,10,0)

pins={}
for node in tree.findall('nets/net'):
    net=p.NETINFO_ITEM(board,node.get('name'))
    board.Add(net)
    for pin in node.findall('node'):
        pins[pin.get('ref'),pin.get('pin')]=net
for comp in tree.findall('components/comp'):
    ref=comp.get('ref')
    lib,name=comp.findtext('footprint').split(':')
    f=p.FootprintLoad(str((root if lib=='Tester72' else libs)/(lib+'.pretty')),name)
    board.Add(f)
    f.SetFPIDAsString(lib+':'+name)
    f.SetReference(ref)
    f.SetValue(comp.findtext('value'))
    f.SetPath(p.KIID_PATH(comp.find('sheetpath').get('tstamps')+comp.findtext('tstamps')))
    if ref in positions:
        x,y,angle=positions[ref]
        f.SetPosition(point(x,y))
        f.SetOrientationDegrees(angle)
    else:
        old=base.FindFootprintByReference(ref)
        f.SetPosition(old.GetPosition())
        if old.IsFlipped():
            f.Flip(f.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(old.GetOrientationDegrees())
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    for pad in f.Pads():
        if pad.GetNumber():
            pad.SetNet(pins[ref,pad.GetNumber()])
assert len(board.GetFootprints())==196
for i in range(1,5):
    board.Add(base.FindFootprintByReference('H'+str(i)).Duplicate())
edge=p.PCB_SHAPE(board)
edge.SetShape(p.SHAPE_T_RECT)
edge.SetStart(point(-14,-29))
edge.SetEnd(point(114,75))
edge.SetLayer(p.Edge_Cuts)
edge.SetWidth(mm(.1))
board.Add(edge)

def label(x,y,text,size=1.15,angle=0):
    t=p.PCB_TEXT(board)
    t.SetLayer(p.F_SilkS)
    t.SetText(text)
    t.SetTextSize(p.VECTOR2I(mm(size),mm(size)))
    t.SetTextThickness(mm(size*.16))
    t.SetPosition(point(x,y))
    t.SetTextAngleDegrees(angle)
    board.Add(t)

label(8,4,'SIMM 72',2.8)
label(8,14,'A4000   /   FPM   /   5 V')
label(50,18,'ADDRESS    /    WRITE    /    READBACK')
label(-7,48,'PLACEMENT PREVIEW',1.6,90)
label(106,48,'SIMM TESTER    +    ECP5',1.6,90)
label(79,68,'PI   /   GPIO')
label(50,-16,'J1')
label(70,-16,'REMOVE POWER BEFORE INSERTION',.8)
label(0,-17,'72',.8)
path=Path('build/preview72.kicad_pcb')
p.SaveBoard(str(path),board)
source=path.read_text()
start=source.index('(footprint "Tester72:')
end=source.index('\n\t)\n',start)
socket=Path('build/socket72.wrl')
socket.write_text(model(wide=True))
source=source[:end]+f'\n(model "{socket.resolve()}" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))'+source[end:]
path.write_text(source.replace('Oscillator.3dshapes/Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm.step',
                               'Crystal.3dshapes/Crystal_SMD_3225-4Pin_3.2x2.5mm.step'))
# SaveBoard writes generic defaults. Use the design's clearances for placement review.
path.with_suffix('.kicad_pro').write_bytes((root/'simm-tester.kicad_pro').read_bytes())

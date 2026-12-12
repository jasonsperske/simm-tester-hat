"""Build the 72-pin routing candidate from the 72-pin netlist."""
import os
from pathlib import Path
from xml.etree import ElementTree as ET
import pcbnew as p


root = Path('hardware/72')
libs = Path(os.environ['KICAD_FOOTPRINT_DIR'])
tree = ET.parse('build/interface72.xml')
base = p.LoadBoard('hardware/simm-tester.kicad_pcb')
board = p.BOARD()
board.SetCopperLayerCount(6)
mm = p.FromMM

def point(x,y):
    return p.VECTOR2I(mm(x+90),mm(y+60))

# Reuse the common Pi, power and FPGA subassemblies as placement anchors.
positions = {'J1':(50,-22,0),'C121':(108,-15,90)}
# Board-local x coordinates in mm. Keep the byte lanes by their J1 contacts.
for i,x in enumerate([81,68,43,111,16,95,30,56]):
    positions[f'U{20+i}']=(x-14,-7,90)
    start=100+2*i+max(0,i-3)
    positions[f'C{start}']=(x-19,-4,90)
    positions[f'C{start+1}']=(x-18,-13,180)
    if i>=3:
        rx=[117,16,87,30,56][i-3]
        positions[f'U{25+i}']=(rx-14,7,-90)
        positions[f'C{start+2}']=(rx-17,13,0)
        for k in range(4 if i==7 else 8):
            positions[f'R{100+(i-3)*8+k}']=(rx-14+1.5*(3.5-k),.1,90)
for i in range(9):
    positions[f'R{6+i}']=(24+i*4,-16,0)
for i in range(5):
    positions[f'R{1+i}']=(52+4*i,7,0)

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
    f.Reference().SetLayer(p.B_Fab if f.IsFlipped() else p.F_Fab)
    f.Reference().SetTextSize(p.VECTOR2I(mm(.6),mm(.6)))
    f.Reference().SetTextThickness(mm(.1))
    f.Reference().SetPosition(f.GetPosition())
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

label(57,13,'SIMM 72',2.2)
label(12,17,'A4000   /   FPM   /   5 V')
label(50,18,'ENGINEERING DRAFT')
label(-7,48,'72-PIN   /   J1',1.6,90)
label(106,48,'SIMM TESTER    +    ECP5',1.6,90)
label(79,68,'PI   /   GPIO')
label(1,-15,'J1')
label(78,-16,'REMOVE POWER BEFORE INSERTION',.8)
label(0,-17,'72',.8)
p.SaveBoard('build/layout72.kicad_pcb',board)
Path('build/layout72.kicad_pro').write_bytes((root/'simm-tester.kicad_pro').read_bytes())

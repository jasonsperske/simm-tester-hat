"""Rev A placement and copper generation, KiCad 9 Python bindings."""
import csv
import os
from pathlib import Path
from xml.etree import ElementTree as ET

import pcbnew as p

root = Path('hardware')
libs = Path(os.environ['KICAD_FOOTPRINT_DIR'])
tree = ET.parse('build/interface.xml')
board = p.BOARD()
board.SetCopperLayerCount(4)
mm = lambda x: round(1000000*x)
point = lambda x,y: p.VECTOR2I(mm(x+90), mm(y+60))
nets, pins = {}, {}
for node in tree.findall('nets/net'):
    name=node.get('name')
    net=p.NETINFO_ITEM(board,name)
    board.Add(net)
    nets[name.split('/')[-1]]=net
    for pin in node.findall('node'):
        pins[pin.get('ref'),pin.get('pin')]=net

locations={}
def place(ref,x,y,angle=0,back=False):
    assert ref not in locations
    locations[ref]=(x,y,angle,back)


def group(prefix, first, coords):
    for i,xy in enumerate(coords):
        place(f'{prefix}{i+first}',*xy)


place('J1',13.17,5.5)
place('J4',13.17,-6.5)
place('J2',56.63,70.23,90,True)
place('J3',93,48)
group('U',1,[(23,15,90),(37,15,90),(51,15,90),(66,15,-90),
             (74,17),(74,11),(45,34),(44,50.3,90),
             (11,34),(11,48),(11,62),(84,23),(92,15,-90),(84,32),
             (72,44),(73,36),(61,30,90),(81,41),(73,52)])
place('Y1',32,34)
group('C',1,[(18,20,180),(18,10.4,180),(32,20,180),(32,10.4,180),(46,20,180),(46,10.4,180),
             (69,20),(78,17,90),(78,11,90),(92,6,90)])
# Supply bypass around the package with space for the via field.
group('C',11,[(41.5+i*3.7,y,0,True) for y in (37.8,40) for i in range(3)])
group('C',17,[(51,31,90,True),(39,35,90,True)])
group('C',19,[(35,25),(40,24.7),(46,24.7),(51,24.7),
              (55.3,28),(55.3,31),(55.3,37),(55.3,40),(49,43.1),
              (35,39),(35,36.7),(35,30.4),(35,28)])
group('C',32,[(38,48,90),(32,30.7),
              (28,45,90),(34,45,90),(28,38,90),(29,60),
              (34,23),(51,22),(61,38),(56,43),(33,41),(31,27),(52,47,90)])
group('R',1,[(57,35),(61,35),(65,35),(69,27,90),(69,31,90)])
group('R',6,[(32+i*4,8.8) for i in range(4)])
group('R',10,[(14+i*4,8.8) for i in range(4)]+[(50+i*4,8.8) for i in range(4)])
group('R',18,[(73,20.6),(71.5,14,90),(69,8.8)])
group('R',21,[(55,51+i*2) for i in range(3)]+[(38,45.1),(46,61),(55,45.1)]+
             [(39,53),(51,51),(40,55.5),(48,55.5),(55,57),(48,58),(44,58),(44,56.2),(44,42.95)])
group('R',36,[(31,48),(48,65),(44,65),(40,65)])
for i,y in enumerate([34,48,62]):
    place(f'L{i+1}',17,y-1)
    place(f'C{45+2*i}',6,y,90)
    place(f'C{46+2*i}',22,y-1,90)
    place(f'R{40+2*i}',16,y+3)
    place(f'R{41+2*i}',12,y+3)
place('F1',25,61,90)
group('R',46,[(10,29),(89,25),(85,13,90),(96,19),(90,21),(88,35),(90,30),(90,32),
              (80,25),(96,9,90)])
group('R',56,[(55,23+i*2,0,True) for i in range(5)]+[(10,54)])
group('C',51,[(80,22,90),(76,23,90),(96,15,90),(80,32,90),
              (76,44,90),(77,36,90),(66,23),(85,41,90),(77,52,90)])

footprints={}
cache={}
for comp in tree.findall('components/comp'):
    ref=comp.get('ref')
    ident=comp.findtext('footprint')
    lib,name=ident.split(':')
    if ident not in cache: cache[ident]=p.FootprintLoad(str((root if lib=='Tester' else libs)/(lib+'.pretty')),name)
    f=cache[ident].Duplicate()
    board.Add(f)
    f.SetFPIDAsString(ident)
    path=comp.find('sheetpath').get('tstamps')+comp.findtext('tstamps')
    f.SetPath(p.KIID_PATH(path))
    f.SetReference(ref)
    f.SetValue(comp.findtext('value'))
    f.SetDNP(ref=='R20')
    x,y,a,back=locations[ref]
    f.SetPosition(point(x,y))
    if back:
        f.Flip(f.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(a)
    f.Reference().SetLayer(p.B_Fab if back else p.F_Fab)
    f.Reference().SetTextSize(p.VECTOR2I(mm(.65),mm(.65)))
    f.Reference().SetTextThickness(mm(.1))
    f.Reference().SetPosition(f.GetPosition())
    f.Value().SetVisible(False)
    for pad in f.Pads():
        if pad.GetNumber():
            pad.SetNet(pins[ref,pad.GetNumber()])
    footprints[ref]=f

assert len(footprints)==len(locations)==148
assert footprints['J2'].FindPadByNumber('2').GetPosition()==point(56.63,72.77)
assert footprints['J2'].FindPadByNumber('39').GetPosition()==point(8.37,70.23)

holes=[(3.5,22.5),(61.5,22.5),(3.5,71.5),(61.5,71.5)]
for i,(x,y) in enumerate(holes):
    f=p.FootprintLoad(str(libs/'MountingHole.pretty'),'MountingHole_2.7mm_M2.5')
    board.Add(f)
    f.SetFPIDAsString('MountingHole:MountingHole_2.7mm_M2.5')
    f.SetReference('H'+str(i+1))
    f.SetBoardOnly(True)
    f.SetExcludedFromBOM(True)
    f.SetExcludedFromPosFiles(True)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    f.SetPosition(point(x,y))

edge=p.PCB_SHAPE(board)
edge.SetShape(p.SHAPE_T_RECT)
edge.SetStart(point(0,-12))
edge.SetEnd(point(100,75))
edge.SetLayer(p.Edge_Cuts)
edge.SetWidth(mm(.1))
board.Add(edge)

with open('build/pads.txt','w') as out:
    for ref,f in footprints.items():
        # J4 is outside the base router grid. Its links are added after routing.
        if ref == "J4":
            continue
        for pad in f.Pads():
            x,y=pad.GetPosition()
            w,h=pad.GetSize()
            if round(pad.GetOrientationDegrees()/90)%2:
                w,h=h,w
            layer=2 if pad.GetDrillSize().x else int(f.IsFlipped())
            print(ref,pad.GetNumber(),pad.GetNetname().split('/')[-1],layer,
                  round(p.ToMM(x)-90,5),round(p.ToMM(y)-60,5),p.ToMM(w),p.ToMM(h),
                  int(pad.GetShape()==p.PAD_SHAPE_CIRCLE),file=out)

with open('build/placement.csv','w') as out:
    w=csv.writer(out)
    w.writerow(['Reference','X_mm','Y_mm','Orientation_deg','Bottom'])
    for ref,loc in locations.items():
        w.writerow([ref,*loc])

def legend(text,x,y,size=1):
    label=p.PCB_TEXT(board)
    label.SetText(text)
    label.SetPosition(point(x,y))
    label.SetLayer(p.F_SilkS)
    label.SetTextSize(p.VECTOR2I(mm(size),mm(size)))
    label.SetTextThickness(mm(size*.16))
    board.Add(label)


legend('J4   /   30-PIN SIMM',50,-1.6)
legend('1',13.17,-1.6,.8)
legend('30',86.83,-1.6,.8)
legend('ONE MODULE ONLY   /   POWER OFF BEFORE INSERTION',50,.05,.82)
legend('J1   /   30-PIN SIPP',50,2)
legend('30',86.83,2.9)
legend('SIMM TESTER',81,66,1.8)
legend('ECP5   /   REV A',81,69,1.1)
legend('ENGINEERING SAMPLE',81,71.5,.8)
legend('JTAG',93,45)
for i,pin in enumerate(('3V3','GND','TCK','TMS','TDI','TDO')):
    legend(pin,97,48+i*2.54,.8)
legend('PI GPIO   /   UNDERSIDE',28,67,.85)
legend('1',56.63,67.65,.8)
for i,rail in enumerate(('3V3','1V1','2V5')):
    legend(rail,17,27.5+i*14)

p.SaveBoard('build/layout.kicad_pcb',board)

"""Measure routed copper and sample adjacent plane coverage for the 72-pin draft."""
from collections import defaultdict
import csv
import math
from pathlib import Path
import pcbnew as p

board=p.LoadBoard('hardware/72/simm-tester.kicad_pcb')
assert board.GetCopperLayerCount()==6
parts={f.GetReference():f for f in board.GetFootprints()}
assert len(parts)==200
bounds=board.GetBoardEdgesBoundingBox()
assert abs(p.ToMM(bounds.GetWidth())-128)<.11
assert abs(p.ToMM(bounds.GetHeight())-104)<.11
assert parts['J2'].IsFlipped()
def local(pt):
    return round(p.ToMM(pt.x)-76,4),round(p.ToMM(pt.y)-31,4)
for i,xy in enumerate([(17.5,51.5),(75.5,51.5),(17.5,100.5),(75.5,100.5)],1):
    assert local(parts['H'+str(i)].GetPosition())==xy
assert local(parts['J2'].FindPadByNumber('2').GetPosition())==(70.63,101.77)
with open('hardware/72/pinout.csv') as f:
    for r in csv.DictReader(f):
        pad=parts['J1'].FindPadByNumber(r['pin'])
        assert local(pad.GetPosition())==(round(64+float(r['x_mm']),4),round(7+float(r['y_mm']),4))

signals=['CLK25','PI_SCLK','MCLK','FLASH_CLK']
bus=[f'{s}{i}_N' for s in ('RAS','CAS') for i in range(4)]+['WE_N']
signals+=bus+['F_'+s for s in bus]
signals+=['CTRL_OE_N','WR_OE_N','RD_OE_N','DP_OE_N','QP_OE_N']
vias=defaultdict(int)
lengths=defaultdict(float)
refs=defaultdict(set)
void=defaultdict(float)
zones=list(board.Zones())
for item in board.GetTracks():
    net=item.GetNetname().split('/')[-1]
    if isinstance(item,p.PCB_VIA):
        vias[net]+=1
        continue
    distance=p.ToMM(item.GetLength())
    lengths[net]+=distance
    if net not in signals:
        continue
    layer=p.In1_Cu if item.GetLayer() in (p.F_Cu,p.In2_Cu) else p.In4_Cu
    samples=math.ceil(distance/.05)
    a,b=item.GetStart(),item.GetEnd()
    for i in range(samples):
        t=(i+.5)/samples
        pt=p.VECTOR2I(round(a.x+t*(b.x-a.x)),round(a.y+t*(b.y-a.y)))
        for zone in zones:
            if zone.GetLayer()==layer and zone.HitTestFilledArea(layer,pt):
                refs[net].add(zone.GetNetname().split('/')[-1])
                break
        else:
            void[net]+=distance/samples

assert all(lengths[s]>0 for s in signals)
assert vias['CLK25']==0 and lengths['CLK25']<7
with Path('build/critical72.csv').open('w') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(['net','trace_mm','vias','adjacent_copper','uncovered_mm'])
    for net in signals:
        writer.writerow([net,round(lengths[net],2),vias[net],' '.join(sorted(refs[net])),round(void[net],2)])
print(f'{len(parts)} footprints including mounts, {sum(vias.values())} vias, {sum(lengths.values()):.1f} mm of track')

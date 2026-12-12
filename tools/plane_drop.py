"""Resistive sheet screening of KiCad In2 fills. No via, pad or ground resistance."""
import warnings
import pcbnew as p
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import MatrixRankWarning, spsolve

# Coordinates from the actual board, mm from the original upper left (now 12 mm below the top).
# Supply terminals held at 0 drop. Sink values are hypothetical amperes.
cases = {
    'PI_5V': ([(56.63,72.77),(54.09,72.77)],
              [(7.7,33.7,.35),(7.7,47.7,.28),(7.7,61.7,.16),
               (82.9,21.3,.5),(83.4,21.3,.5)]),
    'MOD_5V:J4': ([(84,9),(85,9),(86,9)], [(13.17,-6.5,.5),(86.83,-6.5,.5)]),
    'MOD_5V:J1': ([(84,9),(85,9),(86,9)], [(13.17,5.5,.5),(86.83,5.5,.5)]),
    'V1V1': ([(17.4,47),(22,47.5)],
             [(42.6,33.2,.25),(45,33.2,.125),(44.2,35.6,.125),(45.8,35.6,.25)]),
    'V3V3': ([(17.4,33),(22,33.5)],
             [(42.6,31.6,.15),(44.2,31.6,.15),(46.6,31.6,.15),(48.2,34.8,.15)]),
}
board = p.LoadBoard('hardware/simm-tester.kicad_pcb')
origin = board.GetBoardEdgesBoundingBox().GetCenter()
origin.y += 6000000
zones = [z for z in board.Zones() if z.GetLayer() == p.In2_Cu]
warnings.simplefilter('error', MatrixRankWarning)


def point(x,y):
    return p.VECTOR2I(origin.x+round((x-50)*1e6), origin.y+round((y-37.5)*1e6))


def solve(net, step):
    sources, sinks = cases[net]
    net = net.split(":")[0]
    copper = [z for z in zones if z.GetNetname() == net]
    terminals = set()
    for item in [*board.GetTracks(), *board.GetPads()]:
        if item.GetNetname() == net and (isinstance(item,p.PCB_VIA) or
                isinstance(item,p.PAD) and item.GetDrillSize().x):
            terminals.add(tuple(item.GetPosition()))
    assert all(tuple(point(x,y)) in terminals for x,y,*_ in sources+sinks), net
    nx,ny = round(100/step),round(87/step)
    mask = np.zeros((ny,nx),bool)
    for zone in copper:
        box = zone.GetBoundingBox()
        l,t = box.GetOrigin()
        r,b = box.GetEnd()
        start = point(0,-12)
        for j in range(max(0,int((t-start.y)/1e6/step)),min(ny,int((b-start.y)/1e6/step)+1)):
            for i in range(max(0,int((l-start.x)/1e6/step)),min(nx,int((r-start.x)/1e6/step)+1)):
                if zone.HitTestFilledArea(p.In2_Cu, point((i+.5)*step,(j+.5)*step-12)):
                    mask[j,i] = True
    ids = np.full(mask.shape,-1)
    ids[mask] = np.arange(mask.sum())
    a = np.r_[ids[:-1,:].ravel(), ids[:,:-1].ravel()]
    b = np.r_[ids[1:,:].ravel(), ids[:,1:].ravel()]
    valid = (a>=0)&(b>=0)
    a,b = a[valid],b[valid]
    # Each edge spans one square of copper, resistivity assumed 17.2 nΩ m.
    ones = np.ones(a.size)
    matrix = coo_matrix((np.r_[ones,ones,-ones,-ones],
                         (np.r_[a,b,a,b],np.r_[a,b,b,a])), shape=(mask.sum(),)*2).tocsr()
    _,labels = connected_components(matrix)
    def terminal(x,y):
        index = ids[int((y+12)/step),int(x/step)]
        assert index >= 0, (net,x,y)
        return index
    src = [terminal(*xy) for xy in sources]
    loads = np.zeros(mask.sum())
    for x,y,current in sinks:
        loads[terminal(x,y)] += current
    active = np.isin(labels,labels[src])
    assert active[loads>0].all(), f"{net} mesh disconnected at {step} mm"
    active[src] = False
    drops = spsolve(matrix[active][:,active], loads[active])
    return loads.sum(), max(drops) * 17.2 / 18  # mV for 18 µm copper


print('rail,grid_mm,current_A,max_drop_mV_18um,max_drop_mV_35um', flush=True)
for net in cases:
    for pitch in (.2,.125):
        amp, drop = solve(net,pitch)
        print(f'{net},{pitch},{amp:.2f},{drop:.3f},{drop*18/35:.3f}',flush=True)

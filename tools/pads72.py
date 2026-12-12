"""Convert the 72-pin KiCad candidate to the router's component-side coordinate grid."""
import pcbnew as p

board=p.LoadBoard('build/layout72.kicad_pcb')
with open('build/pads72.txt','w') as out:
    for f in sorted(board.GetFootprints(),key=lambda f:f.GetReference()):
        ref=f.GetReference()
        for i,pad in enumerate(f.Pads()):
            x,y=pad.GetPosition()
            w,h=pad.GetSize()
            if round(pad.GetOrientationDegrees()/90)%2:
                w,h=h,w
            layer=2 if pad.GetDrillSize().x else int(f.IsFlipped())
            net=pad.GetNetname().split('/')[-1]
            if not net:
                net=f'HOLE_{ref}_{i}'
                if ref.startswith('H'):
                    w=h=p.FromMM(6)
            print(ref,pad.GetNumber() or '-',net,layer,
                  round(p.ToMM(x)-76,5),round(p.ToMM(y)-31,5),p.ToMM(w),p.ToMM(h),
                  int(pad.GetShape()==p.PAD_SHAPE_CIRCLE),file=out)

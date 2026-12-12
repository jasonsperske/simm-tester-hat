"""Guarded power-stage edits for the A4000 layout. Coordinates in 0.1 mm."""
def refine(routes):
    def trace(net,width,*path):
        for (x,y),(u,v) in zip(path,path[1:]):
            routes.append(f'{net} track 0 {width} {x} {y} {u} {v}')

    # Use separate sense takeoffs at R48 instead of sampling the module plane.
    for old in """MOD_5V track 0 0.13 1060 462 1060 469
MOD_5V track 0 0.13 1060 469 1057 472
MOD_5V track 0 0.13 1057 472 1034 472
MOD_5V via 1034 472
SW_5V track 0 0.38 990 450 1048 450
SW_5V track 0 0.38 1048 450 1053 445
SW_5V track 0 0.38 1053 445 1062 445
SW_5V track 0 0.38 1062 445 1070 453
SW_5V track 0 0.38 1070 453 1070 462""".splitlines():
        routes.remove(old)
    trace('SW_5V',.13,(1004,450),(1028,474),(1067,474),(1070,471),(1070,462))
    trace('MOD_5V',.13,(1003,390),(1052,439),(1057,439),(1060,442),(1060,462))
    # Local input and output bypass connections on F.Cu alongside plane vias.
    for i,rail in enumerate(['V3V3','V1V1','AUX_RAW']):
        y=620+140*i
        trace('GND',.42,(200,y-5),(212,y-5),(217,y),(229,y))
        trace('PI_5V',.48,(200,y+25),(200,y+15),(208,y+7),(217,y+7))
        if i<2:
            trace(rail,.55,(325,y),(340,y+15),(360,y+15))

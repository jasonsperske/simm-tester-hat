"""Rev A copper changes after the grid router. Coordinates are 0.1 mm."""

# Extend the module plane under the long back-side RAS run, stopping
# before the V3V3 via at (74.1,12.1). Keep these out of the router seed.
extensions = ["MOD_5V 378 105 719 152", "MOD_5V 717 105 735 138"]


def refine(routes):
    def line(net, width, *points, layer=0):
        for (x, y), (u, v) in zip(points, points[1:]):
            routes.append(f"{net} track {layer} {width} {x} {y} {u} {v}")

    # Keep SCLK over ground until it clears the core island.
    for old in ("track 0 0.13 287 702 287 484", "track 0 0.13 287 484 294 477",
                "via 294 477", "track 1 0.13 294 477 378 393"):
        routes.remove("PI_SCLK " + old)
    line("PI_SCLK", .13, (287,702), (287,484), (301,470), (301,438))
    routes.append("PI_SCLK via 301 438")
    line("PI_SCLK", .13, (301,438), (317,438), (347,408), (363,408), (378,393), layer=1)

    for i, rail in enumerate(("V3V3", "V1V1", "AUX_RAW")):
        y = 330 + 140*i
        # Bypass loops on F.Cu, with the existing plane connections retained.
        line("GND", .42, (60,y-5), (72,y-5), (77,y), (89,y))
        line("PI_5V", .48, (60,y+25), (60,y+24), (77,y+7))
        if i == 2:
            for a,b,c,d in [(220,625,200,625),(200,625,185,610)]:
                routes.remove(f"AUX_RAW track 0 0.38 {a} {b} {c} {d}")
        line(rail, .75, (185,y), (200,y+15), (220,y+15))

    # Replace plane pickups and the AUX_RAW branch to the inductor.
    for segment in """V3V3 via 143 343
V3V3 track 0 0.2 131 343 143 343
V3V3 track 0 0.2 152 370 144 370
V3V3 via 144 370
V1V1 track 0 0.2 131 483 139 483
V1V1 track 0 0.2 139 483 156 500
AUX_RAW track 0 0.38 185 610 163 632
AUX_RAW track 0 0.38 163 632 143 632
AUX_RAW track 0 0.38 143 641 143 626
AUX_RAW track 0 0.38 143 626 140 623
AUX_RAW track 0 0.38 140 623 131 623
FB0 track 0 0.13 164 370 145 351
FB0 track 0 0.13 145 351 131 351""".splitlines():
        routes.remove(segment)
    line("FB0", .13, (164,370), (157,377), (147,377), (126,356))
    line("AUX_RAW", .2, (143,641), (143,628))
    for i, rail in enumerate(("V3V3", "V1V1", "AUX_RAW")):
        y = 330 + i*140
        line(rail, .2, (131,y+13), (138,y+13), (148,y+23),
             (212,y+23), (220,y+15))
    line("V3V3", .2, (152,370), (152,353))

    # Free the back copper between the two sockets. Move CAS and CASP
    # laterally on the front, then return to the existing pin escapes.
    for old in """CAS_N track 1 0.13 157 55 166 55
CAS_N track 1 0.13 166 55 177 44
CAS_N track 1 0.13 177 44 315 44
CAS_N track 1 0.13 315 44 323 52
CASP_N track 1 0.13 818 55 808 55
CASP_N track 1 0.13 808 55 797 44
CASP_N track 1 0.13 797 44 508 44
CASP_N track 1 0.13 508 44 499 53
DQ1 track 0 0.13 289 34 432 34
DQ1 track 0 0.13 432 34 437 39
DQ1 via 437 39
DQ1 track 1 0.13 437 39 448 50
DQ1 track 1 0.13 448 50 448 63""".splitlines():
        routes.remove(old)
    line("CAS_N", .13, (157,55), (185,27), (323,27))
    routes.append("CAS_N via 323 27")
    line("CAS_N", .13, (323,27), (323,52), layer=1)
    line("CASP_N", .13, (818,55), (798,35), (499,35))
    routes.append("CASP_N via 499 35")
    line("CASP_N", .13, (499,35), (499,53), layer=1)
    line("DQ1", .13, (289,34), (443,34), (448,39))
    routes.append("DQ1 via 448 39")
    line("DQ1", .13, (448,39), (448,63), layer=1)

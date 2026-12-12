# Rev A placement and routing review

[Open the copper in KiCad 9](simm-tester.kicad_pcb) with its adjacent
[project rules](simm-tester.kicad_pro) or review the [six-page assembly and copper PDF](layers.pdf). **Do not fabricate this revision.**

![Rev A top view with memory contacts at the top and Pi header underneath](board.png)

The preview omits the J1 socket and Y1 oscillator bodies. The 100 × 75 mm
outline extends beyond the Pi mounting rectangle. J2 mounts underneath.
The four 2.7 mm mounting holes have 58 × 49 mm spacing. Confirm overhang,
standoffs, connectors, heatsink clearance and pin 1 on a physical template.
J1 is a 2.54 mm square-post socket candidate for SIPP or an adapter.
A bare SIMM edge cannot plug into it. Contact fit remains unverified.

## Follow the copper

| Layer | Purpose |
| --- | --- |
| F.Cu | U7 escape, direct CLK25 from Y1, translators along J1, conversion on the left and module protection on the right |
| In1.Cu | Ground reference across the board |
| In2.Cu | 3.3 V with regions for Pi 5 V, switched module 5 V and 1.1 V core |
| B.Cu | Second escape and signal layer, local bypass under U7, Pi socket |

The 2.5 V auxiliary supply runs on outer copper after F1. The sense
traces for U13 start at the two pads of R48. The load side feeds In2
through three vias. U12 has two input vias. Check Kelvin accuracy against
a calibrated load. The switch, shunt and PCB have no measured current or
temperature margin yet.

The first routed revision has 147 schematic footprints plus four mechanical
holes, 1,626 trace segments and 442 through vias. Signal traces are 0.13 mm,
with 0.20 and 0.38 mm used for selected power paths. Vias use 0.45 mm
lands and 0.20 mm drills. Minimum clearance is 0.125 mm. KiCad 9.0.8 found
zero ERC violations, DRC violations, unconnected items or schematic mismatches.

## Review before release

- Confirm the fabricator's stack-up, hole aspect ratio, mask webs, drill
  registration and BGA escape rules. Inspect acute bends and reduce layer
  changes. Check every back-layer crossing of a power boundary for a nearby
  return path and review clock, strobe and data delays including translators.
- Check copper necks at via fields, voltage drop and regulator current loops.
  Review feedback pickup, decoupling inductance, switch noise and simultaneous
  switching. Add accessible probe points before layout freeze.
- Complete the [power and fault tests](power-and-fpga.md) and compare pin
  mapping against parts in hand. DRC cannot test these conditions.

## Rebuild a candidate

The tracked PCB is authoritative. `make drawings` preserves it. Run
`make validate` for schematic parity and electrical checks. For an
experimental reroute use `make pcb-candidate` with KiCad 9 CLI, matching
pcbnew Python bindings and footprints, and a C++17 compiler. Set
KICAD_FOOTPRINT_DIR to the directory containing the .pretty libraries.
The target writes build/copper.kicad_pcb and build/placement.csv only
under build/. UUIDs can change between runs.

[Placement](../tools/layout.py) uses millimetres from the upper left.
The [router](../tools/route.cpp) searches the two outside layers on a
0.1 mm grid and penalizes congested paths. [Plane rectangles](../tools/planes.txt)
use the same grid, with higher priority for later lines. The
[final pass](../tools/copper.py) replaces specific automatic shunt paths
and fills the zones. If the placement or routing changes, revisit these
overrides before accepting a new candidate. Recheck schematic parity
after any manual edits or board replacement.

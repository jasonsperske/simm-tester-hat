# Rev A placement and routing review

[Open the copper in KiCad 9](simm-tester.kicad_pcb) with its adjacent
[project rules](simm-tester.kicad_pro) or review the [six-page assembly and copper PDF](layers.pdf). **Do not fabricate this revision.**

![Rev A top view with memory contacts at the top and Pi header underneath](board.png)

The render shows the modeled J4 behind J1. The 100 × 87 mm
outline extends beyond the Pi mounting rectangle. J2 mounts underneath.
The four 2.7 mm mounting holes have 58 × 49 mm spacing. Confirm overhang,
standoffs, connectors, heatsink clearance and pin 1 on a physical template.
J4 accepts a 30-pin SIMM edge. J1 is the SIPP post candidate. Their rows
are 12 mm apart with a nominal 7.30 mm gap between socket housings.
Verify clearance to module chips and latches on both sides. Read the
[orientation hold](design.md#j4-direct-edge-socket) before fabrication.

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

The revised layout has 148 schematic footprints plus four mechanical
holes, 1,678 trace segments and 442 through vias. Signal traces use 0.13 and 0.15 mm,
with 0.20–0.75 mm used for selected power paths. Vias use 0.45 mm
lands and 0.20 mm drills. Minimum clearance is 0.125 mm. KiCad 9.0.8 found
zero ERC violations, DRC violations, unconnected items or schematic mismatches.

## Mechanical fit

Print the [1:1 template](fit.svg) at actual size and measure its 50 mm scale.
The assumed host is an 85 × 56 mm Pi with the GPIO edge at the bottom,
rotated 180° relative to the [Pi 5 drawing](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf).
The Pi extends 20 mm left of the tester. The tester extends 35 mm to the
right and 31 mm above the Pi. The template projects all underside footprints
and checks every J2 hole against a 2.54 mm grid relative to the four mounts.

A 6 mm circular envelope touches C57’s rectangular footprint envelope at
H2 and clears J2 by only 0.045 mm at H4. Use insulating hardware with
**5 mm maximum outside diameter** for the fit trial. The minimum nominal
envelope gap is then 0.495 mm. This excludes tolerance and screw eccentricity.
Check the spacing between PCBs against the actual header, cooler, cables,
USB/Ethernet housings and solder tails. Support the overhang during insertion.
No physical compatibility or HAT compliance has been established.

## Critical routing

[Measured net totals](critical.csv) include branches and exclude via barrels.
The 7.06 mm CLK25 trace stays on the front above ground with no vias. The
Pi SCLK layer change moved above the core island, and the MOD_5V region
now extends under the back-side RAS trace. Neither back segment crosses
between named power domains. The return still changes at signal vias.

`make board-review` samples the nearest inner layer beneath each trace
at intervals of at most 0.05 mm. Uncovered length includes pad and via
clearances. Review the four-via MCLK network including the R34 branch,
the 65.11 mm RAS network and DQ fanout with the stack-up and actual loads.
Trace lengths alone cannot establish timing or impedance.

## Power integrity screening

All three bucks now have direct top-layer capacitor paths to VIN and PGND,
0.75 mm links from the inductors to the output capacitors and VOS traces
to the outputs. Check switch coupling and ripple at the sense pins.

[DC model](../tools/plane_drop.py) and [two-grid results](plane-drop.csv)
use a square resistor mesh on filled In2 copper. Each branch has one square
of resistance assuming 17.2 nΩ m resistivity. These are independent test
cases with hypothetical current sinks, not measured loads or a power budget.

| Plane | Test load | Peak drop at 18 µm | Peak drop at 35 µm |
| --- | ---: | ---: | ---: |
| Pi 5 V | 1.79 A | 10.28 mV | 5.28 mV |
| Module 5 V at J1 | 1.00 A | 2.63 mV | 1.35 mV |
| Module 5 V at J4 | 1.00 A | 2.79 mV | 1.43 mV |
| Core 1.1 V | 0.75 A | 4.70 mV | 2.42 mV |
| I/O 3.3 V | 0.60 A | 1.29 mV | 0.67 mV |

Table values use a 0.125 mm mesh. The 0.2 mm run checks sensitivity to
grid size. Sources are ideal contacts. The model excludes the ground return,
outer traces, barrels, switch, shunt, connectors, heat and transient effects.
For example, the nominal 20 mΩ shunt adds 20 mV at 1 A by itself.
Measure the complete path at J2, J1, J4 and U7 under load.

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

[Placement](../tools/layout.py) retains the original datum 12 mm below
the upper left. J4 is at y = −6.5 mm and J1 at y = 5.5 mm.
The [router](../tools/route.cpp) searches the two outside layers on a
0.1 mm grid and penalizes congested paths. [Plane rectangles](../tools/planes.txt)
use the same grid, with higher priority for later lines. The
[final pass](../tools/copper.py) replaces specific automatic shunt paths
and adds the SIMM extension. [Route adjustments](../tools/refine.py)
move the lateral CAS and CASP runs to the front. All 26 signal contacts
connect straight across the back with 12 mm traces. The four remaining
contacts connect through the filled power and ground planes. If the placement or routing changes, revisit these
overrides before accepting a new candidate. Recheck schematic parity
after any manual edits or board replacement.

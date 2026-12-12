# 72-pin A4000 SIMM tester

**First routed engineering draft. Do not fabricate.** This is a separate PCB target.
The existing 30-pin PCB, Pi SPI protocol and bitstream cannot run this interface.

[Probe J1](https://jasonsperske.github.io/simm-tester-hat/a4000.html) ·
[Three-sheet schematic](schematic.pdf) · [KiCad project](simm-tester.kicad_pro) ·
[Draft BOM](bom.csv) · [Pin map](pinout.csv) · [Print drill guide](fit.svg)

## First qualification target

Start with a known-good **4 MiB, 5 V FPM, 1M × 32, single-rank** Fast RAM module
for a desktop A4000. Commodore lists the Motorola MCM32100S-80 in its
[SIMM guide](https://amigadev.elowar.com/read/ADCD_2.1/AmigaMail_Vol2_guide/node0162.html).
Record the exact part, speed suffix, motherboard revision and jumper settings for each trial.
The [A4000 hardware reference](https://amiga.resource.cx/mod/a4000.html) describes
motherboard memory configurations. Accelerator sockets are outside this target.

| Organization | Status |
| --- | --- |
| 4 MiB, 10 row and 10 column bits, x32 | First hardware target. Rank 0 simulated. |
| 8 MiB, two 1M × 32 ranks | Rank 1 simulated. Confirm module wiring and motherboard population separately. |
| x36 | Four optional raw bits in the tester. No parity generation or consistency check. |
| 1 and 2 MiB, including Chip RAM | Deferred until address mapping and refresh requirements are verified for specific parts. |

The [two-channel scope](https://jasonsperske.github.io/simm-tester-hat/a4000.html)
displays individual transactions. Select A or B and choose any J1 contact.
Drag across the traces or use the slider to inspect one 40 ns sample at a time. It cannot determine the capacity, access time or
A4000 compatibility of a physical module. Select only documented 5 V FPM organizations.
J1 leaves pins 19 and 29 isolated, so modules requiring A10 or A11 cannot be fully addressed.
Presence straps 67–70 are open on the tester.

## Socket and electrical review

The candidate [E-tec SM1-072-TV99-99/1M](https://www.e-tec.co.uk/storage/uploads/datasheets/IC38.pdf)
is the standard vertical version. The component-side drawing has pin 1 at lower right.
Print the guide at 100%, check its 50 mm scale, then check all 72 tails, the key and the three pegs
against a purchased sample. The two 44.45 mm contact spans are separated by 6.35 mm.
The 1.65 mm pad diameter is a design choice. Confirm finished hole tolerances,
insertion sweep, latch clearance and access around the Pi before ordering.

The [Micron x32 table](https://www.pjrc.com/mp3/simm/dm53.pdf) provides the baseline.
The [x36 table](https://www.pjrc.com/mp3/simm/dm45.pdf) supplies the parity convention only.
DQ0–31 use zero-based byte ordering. P0–3 occupy pins 36, 37, 35 and 38 respectively.
U20–22 translate address and strobes. U23–27 drive writes, U28–32 receive reads.
U17 gates the five enables. The [ball map](fpga-pins.csv) and [LPF](constraints/board.lpf)
reserve 108 user I/Os including host and controls. Assignments are provisional pending FPGA
place and route and signal integrity review.

The protected power sheet carries forward Rev A values as a starting point.
Measure startup, simultaneous switching, all-rank refresh current, regulator margins and
fault shutoff with a current-limited fixture before connecting valuable memory.
Recalculate the power budget and decoupling for this population.

## First routed PCB

[Editable PCB](simm-tester.kicad_pcb) · [Assembly and copper PDF](layers.pdf) ·
[Top](board.png) · [Angled](angled.png) · [Underside](underside.png)

The 128 × 104 mm outline carries all 196 BOM entries and four mounting holes.
The Pi connector is on the underside. The clock, FPGA, Pi and regulator
placements use Rev A as a starting point. The memory buffers follow the J1
byte groups, with a separate parity bank. The [91 memory I/O assignments](memory-io.csv)
drive both the generated FPGA sheet and the LPF. The Pi and configuration
assignments remain unchanged. The renders use an oscillator package proxy
and illustrative J1 latches, contacts and height.

The four-layer routing trial left open connections. The six-layer draft
uses four signal layers and two plane layers. Confirm the dielectric stack,
via capabilities and cost with a fabricator before committing to this choice.

| Layer | Use |
| --- | --- |
| F.Cu | Parts, short clock, regulator bypass loops and signals |
| In1.Cu | Ground plane |
| In2.Cu and In3.Cu | Signal routing and FPGA escape |
| In4.Cu | 3.3 V with islands for Pi 5 V, switched module 5 V and core 1.1 V |
| B.Cu | Signal routing, Pi connector and FPGA bypass components |

The first pass has 3,412 trace segments and 904 through vias. The rule set
uses 0.125 mm minimum clearance, 0.13 mm signal traces and 0.40 mm vias with
0.20 mm drills. The resulting 0.10 mm annular ring needs fabrication review.
R48 has separate top-side sense takeoffs to U13. The high-current paths,
via current capacity and converter stability still need verification.

### Routing review

The [geometry report](critical.csv) measures total copper length per net.
For branched nets this includes all branches. The script samples the
centerline at intervals of at most 0.05 mm against the adjacent filled
plane, including holes in the plane around vias. These measurements do
not establish impedance, propagation delay or signal integrity.

* CLK25 stays on the top layer for 6.40 mm with ground underneath and no vias.
* Review RD_OE_N first. Its branches total 166.97 mm and use 16 vias.
  Check skew across the five read buffers and the return paths at plane changes.
* Inspect WR_OE_N, the module strobes and FLASH_CLK for reference changes.
  Measure ringing, setup and hold at J1 before qualifying a SIMM.

Use `make review72` to check the tracked PCB with KiCad 9 and its Python
bindings. Run `make pcb-candidate72` with a C++17 compiler to regenerate
the layout separately under `build/candidate72/`. It reads the existing
30-pin board for placement anchors. Inspect any changes before replacing
the tracked PCB. Run `make layers72 previews72` to update the PDF and renders.

## Controller and verification

[SIMM72 RTL](../rtl/simm72.v) reuses the FPM timing engine at 25 MHz.
Supply a nonzero byte mask with valid and hold until ready. Rank 0 selects RAS0/2,
rank 1 selects RAS1/3. CAS0–3 select bytes, including the associated parity contacts.
Writes drive the whole data bus while CAS gates storage. Readback zeros unselected bits.
One RAS-only refresh activates both ranks per row. The nominal interval is 160 clocks
plus scheduling overhead with a 1,024-row counter. Validate electrical timing at J1.

Run from the repository root with Python, Icarus Verilog, Yosys, KiCad and Node installed.

    make drawings
    make sim72 synth72 check72
    make site

The [testbench](../../tests/simm72_tb.sv) uses a single word per rank at a fixed row
and column. It covers all 15 nonzero byte masks, two ranks, parity on/off, read and write,
refresh wrap and asynchronous isolation. Synthesis covers the controller alone.
Next steps are address-alias and retention tests, a wide host transaction format,
board-level ECP5 integration, socket fit checks and electrical review of the routed PCB.

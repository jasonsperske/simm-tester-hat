# 72-pin A4000 SIMM tester

**Active design · schematic and controller prototype.** This is a separate PCB target.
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
insertion sweep, latch clearance and access around the Pi before placement.

The [Micron x32 table](https://www.pjrc.com/mp3/simm/dm53.pdf) provides the baseline.
The [x36 table](https://www.pjrc.com/mp3/simm/dm45.pdf) supplies the parity convention only.
DQ0–31 use zero-based byte ordering. P0–3 occupy pins 36, 37, 35 and 38 respectively.
U20–22 translate address and strobes. U23–27 drive writes, U28–32 receive reads.
U17 gates the five enables. The [ball map](fpga-pins.csv) and [LPF](constraints/board.lpf)
reserve 108 user I/Os including host and controls. Assignments are provisional pending FPGA
place and route, PCB escape and signal integrity review.

The protected power sheet carries forward Rev A values as a starting point.
Measure startup, simultaneous switching, all-rank refresh current, regulator margins and
fault shutoff with a current-limited fixture before connecting valuable memory.
Recalculate the power budget and decoupling for this population. The [top](board.png), [angled](angled.png) and [underside](underside.png)
renders show all 196 BOM entries in an unrouted 128 × 104 mm placement study.
The oscillator uses a package proxy. Socket latches, contacts and height are
illustrative. The shared FPGA, power and host placements come from Rev A.
Run `make previews72` to rebuild the temporary KiCad scene in `build/`.
The scene has no traces or planes and is unsuitable for fabrication.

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
board-level ECP5 integration, physical socket checks and PCB layout.

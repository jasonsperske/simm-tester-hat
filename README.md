# SIMM Tester HAT

## 72-pin Amiga A4000 · active development

[**Open the 72-pin logic scope**](https://jasonsperske.github.io/simm-tester-hat/a4000.html) ·
[Design and qualification plan](hardware/72/) · [Schematic](hardware/72/schematic.pdf) · [Draft BOM](hardware/72/bom.csv)

The first target is a 4 MiB, 5 V FPM Fast RAM SIMM. The [six-layer KiCad board](hardware/72/simm-tester.kicad_pcb)
places 196 components on a 128 × 104 mm outline. This first routing pass
has zero KiCad DRC violations, opens or schematic mismatches.

[Inspect the copper and assembly layers](hardware/72/layers.pdf) ·
[Review the clock and strobe routing](hardware/72/critical.csv) ·
[Open the KiCad project](hardware/72/simm-tester.kicad_pro)

**Engineering draft. Do not fabricate.** Verify the fabrication rules, return
paths, module power budget, physical fit and board-level firmware before
ordering. The socket and oscillator bodies in the renders are illustrative.

[![Routed 72-pin board with a single vertical SIMM socket above the ECP5](hardware/72/angled.png)](hardware/72/angled.png)

| Component side | Underside with Pi header |
| :---: | :---: |
| [![J1 and the read and write buffers](hardware/72/board.png)](hardware/72/board.png) | [![Pi header and bypass components](hardware/72/underside.png)](hardware/72/underside.png) |

### Inspect a 72-pin read

1. Open the [scope](https://jasonsperske.github.io/simm-tester-hat/a4000.html) with **4 MiB**, **×32**, **Read** and **All bytes** selected.
2. Compare **A · pin 40 (CAS0_N)** and **B · pin 2 (DQ0)**. Drag the cursor from 80 to 160 ns. CAS0_N goes low and the example memory drives DQ0 low. Select **Byte 1** alone to see DQ0 stay undriven.
3. Choose either channel and select another J1 contact, or use the channel menus. Press **Play** to loop the ten samples. Focus the slider and use the arrow keys to step by 40 ns.

The waveforms use 120 simulated transactions with ideal memory. Z means
undriven and NC means unused. The supply values are nominal. The 30-pin
load model below applies only to Rev A.

## 30-pin SIMM and SIPP · Rev A

[**Open the virtual bench**](https://jasonsperske.github.io/simm-tester-hat/) · [Bill of materials](https://jasonsperske.github.io/simm-tester-hat/#bom) · [Model and references](https://jasonsperske.github.io/simm-tester-hat/#reference)

A Raspberry Pi add-on for testing 5 V 30-pin SIMM and SIPP DRAM.
Revision A targets 256 KiB through 16 MiB with optional independent parity.
The Pi sends commands over SPI and reports results. The ECP5 FPGA handles
DRAM timing, refresh and comparison.

**Rev A routed engineering draft.** [View the three-page schematic](hardware/schematic.pdf)
or open the [KiCad project](hardware/simm-tester.kicad_pro). The
[FPGA and power design](hardware/power-and-fpga.md) connects the Pi, boot
flash, protected module supply and [memory interface](hardware/design.md).
The [four-layer PCB](hardware/layout.md) passes KiCad DRC and schematic
parity checks. The [board firmware](hardware/firmware.md) meets its 25 MHz
internal clock target and implements an SPI-controlled 256 KiB FPM sweep.
The [Raspberry Pi bench driver](software/bench.md) has passed simulation
against the board RTL. **Do not fabricate.** Socket fit, power integrity
and external timing remain unverified on hardware.

[![Rev A with J4 vertical SIMM behind J1 SIPP](hardware/angled.png)](hardware/angled.png)

| Top side | Underside with Pi header |
| :---: | :---: |
| [![FPGA, translators and supplies](hardware/board.png)](hardware/board.png) | [![GPIO socket and bypass components](hardware/underside.png)](hardware/underside.png) |

**Fit one module only, with power disconnected.** J4 at the rear accepts a
30-pin SIMM edge directly. J1 in front is the SIPP post receptacle. Both
share power and signals. There is no interlock against dual insertion.

The KiCad views use an illustrative [AMP 643930-1 model](hardware/design.md#socket-evidence)
for J4 and representative bodies for J1 and Y1. See the [printable fit template](hardware/fit.svg),
[power and routing review](hardware/layout.md) and [assembly and copper layers](hardware/layers.pdf).

## Explore the 30-pin board in your browser

The [interactive bench](https://jasonsperske.github.io/simm-tester-hat/) runs locally in your browser.
Select a labeled pad or any socket contact, change the input voltage and
module load, then pause the logic analyzer to compare a sample across
signals. Try 1,300 mA to simulate a switch trip. Reduce the load and select
**Re-arm** to resume. The voltage model estimates steady-state behavior.
The digital captures come from the Verilog controller with example data.
No physical device is connected.

The BOM groups the board placements by value, footprint, side and assembly
status. Download the full CSV for one row per reference. The draft includes
generic part values and an unpopulated option.

To preview changes, run `make site` with Python 3, Icarus Verilog and
Node.js 20+ installed. Then run `python3 -m http.server 8000 --directory build/pages`
and open http://localhost:8000. [GitHub Actions](.github/workflows/pages.yml)
builds and tests pull requests, and publishes from main. Refresh the KiCad
renderings and plane estimates when board geometry changes.

## Simulate a 30-pin module

```sh
python3 software/tester.py --simulate-kib 256 --parity --quick
python3 software/tester.py --simulate-kib 256 --parity
python3 software/tester.py --simulate-kib 256 --parity --stuck-low 0x100 --quick
```

The first run probes row, column and parity response and samples 38 words.
The second tests all 262,144 words. The last should fail on bit 8.
The ninth bit models separate DP write and QP read paths. An absent QP
returns a sentinel in simulation. Real floating inputs require bench validation.

A pass applies only to the tested geometry. Compare these two runs to see how
a broken high row line can hide half the module. The first reports a passing
256 KiB candidate. Forcing the expected size exposes the alias.

```sh
python3 software/tester.py --simulate-kib 512 --row-mask 512 --quick
python3 software/tester.py --simulate-kib 512 --row-mask 512 --quick --force-kib 512
```

## Exercise the underlying pattern engine

Run from the repository root with Python 3.9 or later. No Python packages are required.

```sh
python3 software/simm.py
python3 software/simm.py --width 9 --stuck-low 0x100
python3 software/simm.py --words 1024 --width 8 --alias-mask 0x200
```

The first run should pass. The second forces data bit 8 low. The third
makes addresses 0 and 512 share a word. It should report

```text
SIM FAIL address-8 address=0x0 expected=0x0 actual=0x2 xor=0x2
```

Here the test wrote the high address bits into each word. The write at
512 overwrote word 0 with 2. The XOR mask identifies differing readback
bits. It cannot by itself identify a faulty chip. Exit codes are 0 for a
pass, 1 for the first mismatch and 2 for invalid arguments.

## How the patterns work

Each phase fills the whole address space before checking it in ascending
order. This preserves evidence of writes that overwrite another address.

| Phase | Data |
| --- | --- |
| 0, 1 | All zeros, then all ones |
| 2, 3 | Alternating bits reversed on adjacent words, then inverted |
| 4 onward | Successive word-sized slices of the address, low bits first |

The [Verilog generator](hardware/rtl/pattern.v) takes a word address and
phase number. The controller must supply only valid phases. The model
treats every bit as data and makes no assumptions about physical wiring,
refresh, timing or module identification.

## Verify changes

```sh
python3 -m unittest -v
python3 check_rtl.py
```

The second command requires Icarus Verilog (iverilog and vvp). It compares
every phase and address for five small simulated geometries against Python.
These are test cases, not a module compatibility list.

| Command | Checks |
| --- | --- |
| `make test` | Socket geometry, pin mapping, Python tests and a full 256 KiB parity run |
| `make simulate` | Icarus Verilog pattern comparison and controller and board SPI simulations |
| `make synth` | Yosys ECP5 synthesis of the controller and board wrapper |
| `make firmware` | Place, route, audit all 51 I/Os and pack a local bitstream with nextpnr-ecp5 and Trellis |
| `make pcb-candidate` | Regenerate placement and copper under build/ with KiCad 9 pcbnew and C++17 |
| `make netlist` | KiCad XML export compared with the connection table |
| `make render` | KiCad 9 review PDFs in build/ |
| `make pcb-candidate72` | Rebuild the 72-pin layout in build/candidate72 and check it against the schematic |
| `make review72` | Check the 72-pin board and compare measured trace geometry with the tracked report |
| `make layers72` | Refresh the eight-page assembly and copper PDF |
| `make previews72` | Render three views from the checked-in 72-pin PCB with KiCad and its 3D models |
| `make previews` | Refresh three 30-pin README images with KiCad 9 and its 3D models |
| `make board-review` | Check header geometry, mounting envelopes and critical traces with pcbnew |
| `make plane-drop` | Estimate In2 DC loss using pcbnew, NumPy and SciPy |
| `make pads` | KiCad netlist and pad numbers for all 148 component instances |
| `make schematic-pdf` | Refresh the public schematic PDF |
| `make -k validate` | Tests, simulations, synthesis, pad checks, ERC, DRC and schematic parity |

For Snap set `KICAD=/snap/bin/kicad.kicad-cli` if needed. The controller
bench uses a small delayed memory model, exercises x8 and x9 accesses,
checks refresh through a complete counter wrap and interrupts an active write.

See the [build plan](PLAN.md) for the steps to a working board.

## Licensing

Copyright 2026 Jason Sperske. Hardware design sources under
[hardware/](hardware/) including RTL use the
[CERN Open Hardware Licence v2 – Permissive](hardware/LICENSE).
Software, verification code and project documentation outside that
directory use the [MIT License](LICENSE).

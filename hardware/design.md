# Revision A bus interface

**Engineering draft. Do not fabricate or connect a module.** The schematic
integrates both sockets and buffers with the [FPGA, Pi and power circuits](power-and-fpga.md).
See the [routed PCB review](layout.md).

## Component decisions

| Function | Working selection | Evidence and remaining work |
| --- | --- | --- |
| FPGA | LFE5U-25F-6BG256C | [Lattice family data](https://www.latticesemi.com/api/document/download?id=50461) and [orderable package](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5U-25F-6BG256C/9553918). Review the provisional pin assignments against bank load, escape routing and timing. |
| J1 SIPP | PPTC301LFBN-RC | [DigiKey listing](https://www.digikey.com/en/products/detail/sullins-connector-solutions/PPTC301LFBN-RC/810168). Tin, single row, through-hole. SIPP fit pending. |
| J4 SIMM | AMP 643930-1 | DIPLOMATE vertical, single row, 30 contacts. Check availability and sample fit. |
| U1–U3 | [SN74LVC8T245PWR](https://www.ti.com/lit/ds/symlink/sn74lvc8t245.pdf) | TSSOP-24. Address, control and write data only. DIR strapped high. |
| U4 | [SN74LVC541APWR](https://www.ti.com/lit/ds/symlink/sn74lvc541a.pdf) | TSSOP-20 at 3.3 V. Dedicated 5 V-tolerant read receiver. Both enables share RD_OE_N. |
| U5, U6 | [SN74LVC1G125DBVR](https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf) | SOT-23-5 at 3.3 V. U5 drives DP, U6 receives QP. |
| Module supply | TPS2553DBVR-1 and INA226AIDGSR | Latch-off switch and I2C monitor. Verify thresholds, timing and thermal margin on the bench. |

## Socket evidence

The [Sullins 10492 rev H drawing](https://www.sullinscorp.com/drawings/78_P%28N%29PxCxxxLFBN-RC%2C_10492-H.pdf)
specifies a 30-position span of 73.66 ±0.10 mm on a 2.54 mm grid.
The recommended hole is 1.02 ±0.05 mm. Confirm finished plated diameter
with the fabricator. J1 uses 1.80 mm copper pads, a 76.70 × 2.54 mm
nominal body, 8.50 mm tall, and a square pin 1 pad at the left when viewed
from above with the Pi header below. The receptacle has no key.
The polyester housing calls for wave processing. Review the assembly order.

The drawing specifies 0.64 mm square mating posts. Measure SIPP leads,
engagement, insertion force and continuity before trusting direct fit.

### J4 direct edge socket

The [1987 AMP IC Sockets catalog, p. 30](https://bitsavers.trailing-edge.com/components/amp/catalogs/1987_87-798_AMP_IC_Sockets.pdf#page=30)
lists the **643930-1** tin-finish vertical DIPLOMATE. The [single-row board
pattern and module drawing on p. 32](https://bitsavers.trailing-edge.com/components/amp/catalogs/1987_87-798_AMP_IC_Sockets.pdf#page=32)
are the basis for the [J4 footprint](Tester.pretty/AMP_643930-1.kicad_mod).
The [local 3D model](Tester.3dshapes/AMP_643930-1.wrl) represents the nominal
envelope with simplified guides, latches and contacts. It is unsuitable for
checking mating forces, ejector travel or tooling.

| Feature | Drawing and layout decision |
| --- | --- |
| Socket body | 96.52 × 6.86 mm, height 12.95 mm, 89.26 mm slot |
| Module | 88.90 mm long, 1.27 ±0.08 mm thick across contacts |
| Contact holes | 30 on 2.54 mm pitch. Finished diameter 0.99 ±0.08 mm, selected copper land 1.80 mm |
| Peg centers | 92.71 mm apart. Left peg 9.525 mm before first contact, right peg 9.525 mm beyond last |
| Nonplated holes | Drawing calls for 0.062 and 0.093 inch with +0.002/−0 inch tolerance. Selected midrange targets 1.60 and 2.39 mm. Confirm finished tolerances with the fabricator |

**Orientation hold.** The catalog hole view has the small peg on the left.
It does not explicitly number the first hole. The layout assumes the small
peg is beside contact 1 in top view. Before fabrication, check the exact
connector against the [full-scale print](fit.svg) and use an unpowered
breakout or dummy edge to verify keying and continuity end to end. Check
asymmetric pins 2 (CAS), 9 (ground), 27 (RAS) and 29 (DP) in addition to
both 5 V contacts. The supply pins alone cannot detect reversal. A generic
30-pin socket or another AMP series may have different mounting holes.

J4 and J1 are permanently in parallel, including CASP, DP, QP, the R20
option on pin 24 and both protected supply contacts. **Insert one module
only and disconnect power before changing it.** Both sockets energize
together. Two modules could drive the bus at once. There is no socket
selection in software. Check the empty connector's loading and reflections
with each socket populated separately.

## Electrical checks

The reference is [TI TM4100EAD9, SMMS419C](https://www.perceptive-ic.com/uploads/caiji/20220901/446487.pdf),
a 4M × 9 module. Page 1 agrees with the proposed contacts after converting
DQ1–8 to DQ0–7, except pin 24 is NC. R20 is an unpopulated A11 option.
Only populate after verifying another module's pinout. Smaller modules can
also omit address lines. The 256 KiB bench target needs its own data sheet.

* **Read.** The module guarantees VOH ≥ 2.4 V. The original 5 V B port
  of the 8T245 needs 0.7 × VCC, or 3.5 V at nominal supply. U4 and U6
  accept 5.5 V inputs at 3.3 V supply and require VIH ≥ 2.0 V. Static high
  margin is 0.4 V. VOL ≤ 0.4 V against VIL ≤ 0.8 V leaves 0.4 V low margin.
* **Write.** U1–U3 translate 3.3 V to switched MOD_5V. U5 drives one
  TTL-level DP input. Its light-load VOH guarantee at 3.0 V is 2.9 V
  at 100 µA. With R19 = 47 kΩ ±1%, worst-case static load at 3.6 V
  is 3.6 V / 46.53 kΩ + 10 µA input leakage = 87.4 µA. This leaves
  0.5 V static high margin. When disabled, combined 20 µA leakage
  could produce 0.95 V. Treat DP as undefined until U5 drives it.
  Keep CASP high through turnaround and verify settling at the socket.
* **Idle.** R1–R5 bias active-low enables off. R6–R9 pull strobes up
  to MOD_5V. R10–R19 weakly pull data and parity low. Check worst-case
  leakage, bus capacitance, ringing and power-off injection on both rails.
  Provide defined FPGA-side inputs during configuration and hard-gate
  enables off unless configuration, power-good and fault status permit.
* **Power.** The fastest reference grade lists 945 mA at minimum cycles.
  Budget module inrush separately from FPGA and Pi loads. Do not assume
  the Pi header can supply the total. Verify empty-socket behavior first.
  Isolate the bus on faults and before power removal. Insert only with power off.

## Controller contract

[dram_controller.v](rtl/dram_controller.v) accepts one request on a rising
edge with valid and ready high. Row, column, write, parity and wdata are
latched. Pulse done returns completion after precharge. Read rdata[8] is QP
or zero in x8 mode. Connect addr to F_A, strobes to F_*_N, data_out[7:0]
to WDQ, data_in[7:0] to RDQ, and bit 8 to F_DP / F_QP respectively.
Use independent active-low enables through U17.
Assert reset before use. Release reset and run synchronously after stable
power. Dropping either aborts without completion and restarts initialization.
The [SPI wrapper](firmware.md) supports single accesses and pattern sweeps.
Page bursts and run-time timing registers remain open.

| Default at 25 MHz | Interval | Reference check |
| --- | --- | --- |
| Startup | 250 µs plus 8 RAS-only cycles | Provisional, verify device initialization requirements |
| Row hold, column setup | 40 ns each | Early WE and data enabled one clock before CAS |
| CAS low to sampling | 120 ns | Include both translator paths and FPGA setup in measured budget |
| RAS low, normal access | 240 ns | 80 ns minimum for slowest reference grade |
| RAS-only low, precharge | 120 ns each | Minimum RAS high 60 ns for slowest grade |
| Refresh scheduling | 160 clocks plus arbitration | 2048 rows at up to 171 clocks each take 14.01 ms or less |

The reference calls for 1024 refresh cycles per 16 ms. The controller
walks all 11 row bits. The default 80 ns RAS-to-CAS delay exceeds the
table's access-time guarantee window (note 14). Validate sampling from
column and CAS on a scope. No speed grade is implied. Parameters are
compile-time positive counts up to 65535, ROW_BITS 1–12. Recalculate
refresh bounds for every change, especially 12-bit rows. The default
period is too long for a device requiring 4096 refreshes in 16 ms.

## Reproduction and release gates

`make drawings` regenerates the three sheets, libraries, tables, LPF and
generated CSVs. It preserves the PCB. `make netlist` compares KiCad's
export with [connections.csv](connections.csv). `make render` exports review
PDFs. `make validate` checks ERC, DRC and schematic parity. The [layout
review](layout.md) describes the separate candidate rebuild.

The 100 × 87 mm four-layer outline is provisional. Confirm host mounting,
keep-outs and insertion clearance. Reserve probes for RAS, CAS, WE, CASP,
DQ0, A0, clock, ground and switched 5 V. Verify the 3.3 V interface banks,
power sequencing, translation delays, impedance and fault shutdown before
connecting memory. The [host header](pi-header.csv) is still a proposal.

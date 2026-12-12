# Revision A bus interface

**Engineering draft. Do not fabricate or connect a module.** The schematic
covers the socket, buffers, bias resistors and local bypass. Only J1 is
placed. The FPGA, power tree, fault gates and host are still missing.

## Component decisions

| Function | Working selection | Evidence and remaining work |
| --- | --- | --- |
| FPGA | LFE5U-25F-6BG256C | [Lattice family data](https://www.latticesemi.com/api/document/download?id=50461) and [orderable package](https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5U-25F-6BG256C/9553918). Verify bank voltages, configuration pins, oscillator input, escape routing and assembly before assigning balls. |
| J1 carrier | PPTC301LFBN-RC | [DigiKey listing](https://www.digikey.com/en/products/detail/sullins-connector-solutions/PPTC301LFBN-RC/810168). Tin, single row, through-hole. SIPP fit pending. |
| U1–U3 | [SN74LVC8T245PWR](https://www.ti.com/lit/ds/symlink/sn74lvc8t245.pdf) | TSSOP-24. Address, control and write data only. DIR strapped high. |
| U4 | [SN74LVC541APWR](https://www.ti.com/lit/ds/symlink/sn74lvc541a.pdf) | TSSOP-20 at 3.3 V. Dedicated 5 V-tolerant read receiver. Both enables share RD_OE_N. |
| U5, U6 | [SN74LVC1G125DBVR](https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf) | SOT-23-5 at 3.3 V. U5 drives DP, U6 receives QP. |
| Module supply | [TPS2553](https://www.ti.com/product/TPS2553) and [INA226AIDGSR](https://www.ti.com/product/INA226/part-details/INA226AIDGSR) | Candidates only. Determine current limit, fault latch, shunt and thermal margin. The switch limits current. A separate shutdown path is required. |

This is a design shortlist. Procurement, passives, clock, configuration
flash and regulators remain open. No supplier availability is guaranteed.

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
An adapter with matching square posts could instead carry a SIMM edge socket.
Allow one module at a time. The adapter needs retention, polarization,
clearance and signal-integrity checks.

[A-A-55162 table and vendor cross-reference](https://landandmaritimeapps.dla.mil/Downloads/MilSpec/Docs/A-A-55162/aa55162.pdf)
identify AMP 821829-2 as a single-row SIMM socket candidate. The indexed
text alone does not establish the peg locations or pin orientation.
Obtain the dimensional figure, vendor drawing and a sample. Do not substitute
the J1 hole pattern for this socket.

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
Use independent active-low enables through the pending fault gates.
Assert reset before use. Release reset and run synchronously after stable
power. Dropping either aborts without completion and restarts initialization.
No host SPI bridge, page bursts or run-time timing registers exist yet.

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

Only regenerate with `make drawings` on a clean tree. It replaces the
sheet, board, symbol/footprint libraries, library tables and connection CSV.
Retire the generator before manual layout. `make netlist` compares KiCad's
export with [connections.csv](connections.csv). `make render` exports review
PDFs. With KiCad 9.0.7 the incomplete sheet reports 34 dangling labels,
25 undriven inputs and three undriven supply nets. DRC reports two
unrouted pairs (J1 pins 1/30 and 9/22). No errors are waived.

The 100 × 75 mm four-layer outline is provisional. Confirm host mounting,
keep-outs and insertion clearance. Reserve probes for RAS, CAS, WE, CASP,
DQ0, A0, clock, ground and switched 5 V. Verify the 3.3 V interface banks,
power sequencing, translation delays, impedance and fault shutdown before
connecting memory. The [host header](pi-header.csv) is still a proposal.

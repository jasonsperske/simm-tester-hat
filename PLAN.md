# Revision A build plan

The first bench target is a 256K × 8 module with a ninth parity bit.
Start with fast page mode (FPM). Investigate EDO compatibility separately.

## Current checkpoint

- [x] Create a provisional socket symbol, Pi pin map and four-layer floorplan.
- [x] Probe simulated row and column aliases and independent parity response.
- [x] Compare FPGA pattern data with software and inject address and bit faults.
- [x] Check J1 against the Sullins PCB drawing and audit 192 interface pins.
- [x] Simulate single-word FPM accesses, refresh and abort. Synthesize for ECP5.
- [x] Add the AMP 643930-1 direct SIMM socket from the AMP single-row drawing and route it in parallel with J1.
- [ ] Check actual SIPP contact fit and SIMM peg orientation, keying, insertion clearance and continuity.
- [x] Integrate three KiCad sheets with power gating and 51 ECP5 user pin assignments.
- [x] Check schematic ERC, netlist, pad numbering and static permission logic.
- [x] Place all 148 components, route the BGA and power planes and check schematic parity.
- [x] Integrate the FPGA SPI bridge, test fault shutdown and meet 25 MHz in nextpnr.
- [ ] Review the rail budget, return paths, FPGA escape, reset and DP settling.
- [x] Exercise the Pi command driver against simulated FPGA, including IRQ and fault reporting.
- [x] Review clock references, regulator loops, estimated In2 losses and nominal mounting geometry.
- [ ] Verify Pi GPIO and INA226 on hardware, mounting height and socket fit, then characterize known modules.

| Capacity (KiB) | Candidate row × column bits |
| --- | --- |
| 256 | 9 × 9 |
| 512 | 10 × 9 |
| 1024 | 10 × 10 |
| 2048 | 11 × 10 |
| 4096 | 11 × 11 |
| 8192 | 12 × 11 |
| 16384 | 12 × 12 |

These are simulation hypotheses. Real organizations can differ.

## Next milestones and acceptance criteria

1. **Verify the interface.** Obtain module and socket drawings, an exact
   FPGA package and sourced parts. Reconcile every contact, rail and
   translation path in the [design record](hardware/design.md). Review
   footprints at actual size. Prototype the translated bus on a development board.
2. **Build the ECP5 controller.** Implement programmable row, column,
   read, write, precharge and refresh cycles. Simulate a timed DRAM model.
   Assert safe turnaround, refresh under host stalls and disabled outputs
   during configuration, power loss, reset and cancellation.
3. **Probe real interfaces.** Qualify presence using current and repeatable
   access. Add floating QP and stuck-line cases, manual geometry override,
   confidence reporting and FPM versus EDO experiments.
4. **Extend diagnostics.** Add walking bits, March C−, seeded random data,
   block moves, retention and burn-in. Compare bounded failure records and
   per-bit counters against injected faults. Preserve actual word addresses.
5. **Measure timing.** Synthesize and place with ECP5 constraints. Calibrate
   tRAC, tCAC, tRC, tPC and tRP sweeps at the socket with a scope. Establish
   achievable resolution before reporting margins or speed grades.
6. **Complete KiCad design.** Check each net against selected parts, review
   current protection, stack-up, decoupling and return paths. Run ERC, DRC,
   mechanical and assembly reviews. Resolve every finding.
7. **Prepare PCBWay files after review.** Audit Gerbers, plated and nonplated
   drills, stack-up, BOM with manufacturer numbers, placement and assembly
   drawings against tagged source. Review the package before ordering.
8. **Integrate the Pi and validate.** Implement SPI control and IRQ/polling,
   CLI batch operation, SQLite history and browser reports. Include timing,
   voltage, current and elapsed time in exports. Verify empty-socket rails
   and shutdown first, then expendable modules, known faults and reference
   capacities. Publish captures and repeatable results by board revision.

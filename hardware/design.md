# Revision A design record

The [module](simm-pinout.csv) and [Pi](pi-header.csv) tables transcribe
the proposed handoff assignments. Neither is a released wiring specification.
Pi numbers are physical header contacts with BCM numbers in a separate column.
The schematic symbol is logical only. Verify pin 1, the mating face, A11
availability and parity contacts against purchased samples and drawings.
A SIMM socket plus SIPP adapter remains an option if two sockets create
excessive stubs. Allow only one module at a time.

## Proposed interfaces

| Block | Candidate and review needed |
| --- | --- |
| Host | Pi SPI0 CE0, completion interrupt, reset and independent power disable. Check boot pulls, GPIO ownership and supply budget. |
| Controller | LFE5U-25F, 25 MHz reference and W25Q32JV flash. Choose package, pin banks, JTAG and boot mode before pin assignment. Budget core, auxiliary and I/O rails. |
| Address and strobes | Two fixed-direction SN74LVC8T245 devices for A0–11, /RAS, /CAS, /WE and /CASP. Establish inactive levels on the module side. |
| Data | Third SN74LVC8T245 for DQ0–7. Disable outputs before changing direction. Determine dead time from both devices and measured delays. |
| Parity | Separate DP (to DRAM) and QP (to FPGA) channels with independent translation. Verify high impedance behavior when parity is absent. |
| Power | Current-limited switched 5 V with hardware fault shutdown, INA226 telemetry and local decoupling. Check inrush, shunt drop, temperature and unpowered leakage. |
| Identification | Optional 24C32 on ID pins, separate from monitor I2C. Extended board outline has no HAT compliance claim. |

[TI's translator specification](https://www.ti.com/product/SN74LVC8T245)
references DIR and OE to VCCA. Plan A at 3.3 V and B at switched 5 V.
Use a hardware disable default during reset and configuration. Verify
isolation through rail ramps, input thresholds and power-off behavior before
enabling a module. Require power off for insertion and removal. Fault or
abort must stop bus drive and isolate the module before power removal.

## KiCad workflow

The drawing proposes 100 × 75 mm, 1.6 mm FR-4, signal / GND / power / signal.
All rectangles on Dwgs.User represent space reservations. Check enclosure,
mounts, Pi clearance and insertion envelope from dimensioned drawings.
Reserve probes for /RAS, /CAS, /WE, /CASP, DQ0, A0, clock, GND and switched 5 V.

Only run `make drawings` on a clean working tree. It replaces the draft
schematic, local symbol library, library table and board from the generator
and module CSV. Retire the generator before beginning manual wiring or layout.
KiCad 9.0.7 opened both drawings. ERC reports 30 unconnected pins. DRC has
no routed circuitry to assess. No fabrication exports are authorized by
these results.

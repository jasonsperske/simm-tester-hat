# From simulation to a first board

## 1. Establish a test reference

- [x] Model stuck-low data bits and ignored address bits.
- [x] Compare a parameterized FPGA pattern generator against the model.
- [ ] Add a sequencer with request, ready and read-response signals.
      Test stalls on the first and last words, reset during a pass,
      and capture of the first mismatch. Compare full traces against Python.

## 2. Choose one reference configuration

Record the exact module markings, socket part number, host and FPGA.
Collect manufacturer drawings and data sheets before assigning pins.

| Decision | Evidence needed |
| --- | --- |
| Module geometry | Row and column bits, banks, data width and parity arrangement |
| Electrical interface | Supply tolerances, logic thresholds, bus direction and reset state |
| Timing | Read, write, precharge, refresh and turnaround limits for the selected speed grade |
| Mechanical fit | Host drawing, mounting holes, connector orientation and SIMM insertion clearance |
| FPGA | Usable pins per voltage bank, clock source, configuration and programming path |

Publish a reviewed pin map and timing budget for that configuration.
Defer additional module families until the first passes bench tests.

## 3. Develop the controller and KiCad design

- Convert timing limits to clock cycles and verify refresh during host stalls.
  Simulate read/write turnaround and assert that drivers never contend.
- Define host commands for start, abort, status and first error. Test the
  same command sequence against a simulated pass and a known failure.
- Capture power, configuration, host interface and socket sheets in KiCad.
  Cross-check every socket pin against the drawing and FPGA constraints.
- Verify footprints at actual size, run electrical and layout checks,
  and review the BOM and assembly drawings before ordering prototypes.

## 4. Validate a prototype

Record board revision, firmware commit and instruments. With the socket
empty verify rails, reset and idle bus state. Capture control timing before
testing a known-good expendable module. Memory tests overwrite all contents.
Repeat with a known fault and compare the reported address and mask.
Publish captures, compatibility results and reproducible fabrication files
alongside the tagged sources.

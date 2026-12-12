# Rev A board firmware

[board.v](rtl/board.v) connects the [51 constrained signals](constraints/board.lpf)
to the FPM controller, pattern generator and a Pi SPI slave. The automated
sweep targets **256 KiB FPM, 9 row and 9 column bits**. The independent
ninth data bit is raw parity storage. The FPGA does no parity calculation.
All writes and sweeps destroy data. This is a simulation and timing review
build. The [Python bench driver](../software/bench.md) exercises this interface.
The separate geometry tester still operates on simulated memory.

## Reproduce

Run `make board-sim` with Icarus, then `make firmware` with Yosys,
nextpnr-ecp5, ecppack and the Trellis database. Set `ECPPACK_FLAGS` to
`--db /path/to/database` when necessary. Outputs under build/ include
board.json, routed.json, timing.json, nextpnr.log, board.config and board.bit.
The build checks all placed I/O locations, directions and standards against
the pin table and verifies a dynamic MISO output enable after routing.
Yosys reports limited tri-state support. Check actual release time on a scope.

The Rev A run on the -6 speed grade met 25 MHz with a reported 57.09 MHz
internal clock limit. This does not establish SPI timing, external DRAM setup
and hold, reset recovery, flash boot or a module speed grade. No programming
step runs. Use the [power review](power-and-fpga.md) before any bench work.

## SPI contract

Use SPI0 CE0, mode 0, MSB first, exactly eight bytes per selection. Start
with SCLK at or below 1 MHz. Allow at least 500 ns from select to first
rising edge, from final falling edge to deselect and between frames. Check
these intervals on the Pi. CLK25 oversamples the inputs. MISO is released
when deselected or in reset. Status is captured at selection and the
command is applied after deselection, so poll again for its outcome.

| Opcode in bits 63–56 (hex) | Request |
| --- | --- |
| 00 | Poll at any time |
| 01 | Clear sticky IRQ and protocol error |
| 10 | Arm only with the complete frame `1053494d4d41524d` |
| 11 | Disarm, abort and clear fault, IRQ and protocol error |
| 20 / 21 | Read / write. Row in 39–28, column in 27–16, x9 if bit 9 set, write data in 8–0 |
| 30 | Sweep from zero through inclusive word index in 33–16. Set bit 9 for x9 |

Zero unused request fields. For example, `30000003ffff0200` selects a
full x9 sweep. Each phase fills the range then reads it back. The order is
zeros, ones, checkerboard, inverse checkerboard and low-to-high address
slices (two x9 or three x8). The first mismatch stops the sweep.

| Response bits | Meaning |
| --- | --- |
| 63–56 | 0x51 signature |
| 55–48 | Armed, online, busy, IRQ, fault, protocol error, mismatch, active alert, in descending order |
| 47–45, 44 | Phase starting at zero, x9 selected |
| 39–16 | Physical row and column as two 12-bit fields. For a sweep reconstruct the index as row × 512 + column |
| 8–0 | Last read sample, high bit zero for x8. Valid after read or compare completion |

GPIO25 is the active-high IRQ. Check fault and protocol error before using
results. Completion and first failure assert IRQ. A new accepted memory
operation clears the previous mismatch and IRQ. ACK does not clear a fault.
Bad keys, invalid lengths, unknown commands and memory operations while
offline or busy set protocol error and IRQ. No requests are queued behind
an active operation.

## Power and reset

Start with GPIO23 (PI_ALLOW) low and GPIO24 (PI_RESET_N) low. Release reset,
check the signature, then assert PI_ALLOW and issue ARM only when authorized.
PI_ALLOW gates the hardware switch independently of the SPI key. Even if
PI_ALLOW is low, ARM can remain pending for 50 ms. Release of BUS_BLOCK
and assertion of MOD_OK and FAULT_N are qualified for three CLK25 cycles.
Online permits one pending request during the 250 µs startup and eight
initial refresh cycles. The wrapper sets 12 refresh bits and an 80-clock
interval, overriding the standalone defaults. At 91 clocks including
arbitration, 4096 rows take 14.91 ms.

Loss of permission while online asynchronously inhibits the controller.
The wrapper then drops ARM and latches fault. Startup timeout and sampled
FAULT_N low also trip. ALERT_N is telemetry only. For normal shutdown wait
for idle, issue OFF and lower PI_ALLOW. A trip requires investigation and
explicit OFF before rearming. Never automate retries. There is no host
heartbeat timeout after startup. Confirm the socket is discharged before
handling a module.

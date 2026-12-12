# Raspberry Pi bench driver

[pi.py](pi.py) controls the [Rev A firmware](../hardware/firmware.md).
This is untested on physical hardware. J1 (SIPP) and J4 (SIMM) are wired
in parallel. Fit only one module and disconnect power before handling either. Keep the board off the Pi until the
[power review](../hardware/power-and-fpga.md) and independent current-limited
bench tests are complete. The regular [simulator](tester.py) needs no Pi packages.

## Host setup for a qualified prototype

Use Python 3.10+ and install the optional dependencies in a virtual environment
from the repository root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r software/requirements-pi.txt
.venv/bin/python -m software.pi --help
```

Enable I²C on GPIO2/3. Keep the kernel SPI0 controller disabled and leave its
pins free. The driver generates SPI mode 0 with [libgpiod v2](https://pypi.org/project/gpiod/)
on the [header GPIOs](../hardware/pi-header.csv). This gives explicit select
setup, hold and inactive times. Each half-cycle has a 2 µs minimum wait.
Linux scheduling can extend a frame. All DRAM timing and refresh stay in
the FPGA. Reserve the bus exclusively for this board.

Use `gpioinfo` to identify the header chip. The examples assume gpiochip0
and I²C bus 1. The driver checks GPIO23–25 line names and requests the
seven control and SPI lines together. The user must have permission to
access both devices. Check timing and levels on an oscilloscope before
using memory.

## Commands

The disarmed check resets user logic, checks its signature, checks IRQ low
and reads the INA226 identity and voltage/current registers. It holds
PI_ALLOW low throughout. Inspect the reported socket voltage independently.

```sh
.venv/bin/python -m software.pi check --chip /dev/gpiochip0
```

For a separately validated 256 KiB FPM board and expendable memory only,
the following example overwrites the first 512 words in x9 mode.

```sh
.venv/bin/python -m software.pi sweep --chip /dev/gpiochip0 --destructive --words 512 --parity
```

Omit `--parity` for x8. The default sweep covers 262144 words. There is no
automatic hardware geometry or parity detection. A JSON result reports
status, last or failing address, pattern, expected and actual data, XOR
mask and supply snapshots. Exit 0 indicates successful communication or
a passing sweep, 1 a mismatch, and 2 a driver or usage error. The Python
API also supports `Tester.word(row, column, parity, value)` inside a powered
session. Omitting value reads a word.

The [INA226](https://www.ti.com/lit/ds/symlink/ina226.pdf) at 0x40 must
already be in continuous shunt and bus conversion mode. The driver uses
1.25 mV per bus count and 2.5 µV per signed shunt count across nominal
20 mΩ. This measures the entire switched branch. The driver does not
reprogram calibration or alert thresholds. Provisional software limits are
100 mV maximum before arming, then 4.58–5.25 V and −10 to 1000 mA. These
are engineering choices for initial testing. Recheck calibration, tolerances,
conversion time and transients with a dummy load.

The driver polls the status snapshot and checks GPIO25 at completion. It
allows 250 ms for qualification and 10 s per transaction. FPGA startup
timeout remains 50 ms. Normal exit sends OFF and checks disarm. Exceptions
and Ctrl-C lower GPIO23 and assert reset through a finally block. There is
no retry loop. Polling cannot catch all transients, and a stuck process,
blocked syscall or forced kill can bypass cleanup. Keep independent hardware
shutdown available. Verify the socket has discharged before changing memory.

## Test without hardware

`python3 -m unittest test_pi` checks framing, telemetry and shutdown with
mock lines. `make board-sim` also connects the Python command layer to
Icarus through [check_host.py](../check_host.py). The simulation substitutes
the physical GPIO, monitor, power supervisor and DRAM. It exercises actual
RTL transactions, an injected ninth-bit failure and OFF.

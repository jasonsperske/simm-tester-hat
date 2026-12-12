# SIMM Tester HAT

An open hardware project for diagnosing vintage SIMM memory modules.
The first milestone is a simulator and a matching FPGA test pattern generator.
No physical module or host is supported yet.

## Try a simulated module

Run from the repository root with Python 3.9 or later. No Python packages are required.

```sh
python3 simm.py
python3 simm.py --width 9 --stuck-low 0x100
python3 simm.py --words 1024 --width 8 --alias-mask 0x200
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
treats every bit as data and makes no assumptions about parity wiring,
refresh, timing or module identification.

## Verify changes

```sh
python3 -m unittest -v
python3 check_rtl.py
```

The second command requires Icarus Verilog (iverilog and vvp). It compares
every phase and address for five small simulated geometries against Python.
These are test cases, not a module compatibility list.

See the [build plan](PLAN.md) for the steps to a working board.

## Licensing

Copyright 2026 Jason Sperske. Hardware design sources under
[hardware/](hardware/) including RTL use the
[CERN Open Hardware Licence v2 – Permissive](hardware/LICENSE).
Software, verification code and project documentation outside that
directory use the [MIT License](LICENSE).

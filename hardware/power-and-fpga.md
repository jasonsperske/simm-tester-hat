# FPGA and module power review

Open [the schematic PDF](schematic.pdf) or load [the root sheet](simm-tester.kicad_sch)
in KiCad 9. Sheet 1 contains both sockets and level translation. Sheet 2
contains the FPGA, Pi header and configuration circuit. Sheet 3 supplies
the rails and gates the five output enables. See the [routed board](layout.md)
and [firmware protocol](firmware.md).

## Signal paths

```mermaid
flowchart LR
  Pi[Pi header J2] <-->|SPI + IRQ| FPGA[ECP5 U7]
  Flash[MSPI flash U8] --> FPGA
  FPGA -->|Address and strobes| A[U1 and U2]
  A --> Socket[J1 SIPP or J4 SIMM]
  FPGA -->|WDQ and DP| W[U3 and U5]
  W --> Socket
  Socket --> R[U4 and U6]
  R -->|RDQ and QP| FPGA
  Pi -->|5 V| Switch[U12 latch-off switch]
  Switch --> Shunt[R48 shunt]
  Shunt -->|MOD_5V| Socket
  Shunt --> Monitor[U13 INA226]
  Monitor -->|I2C| Pi
  Pi -->|PI_ALLOW| Gates[U19 and U15]
  FPGA -->|DONE and ARM| Gates
  Gates -->|SW_EN| Switch
  Gates --> Verify[U18 / U14 / U16]
  Switch -->|FAULT_N| Verify
  Shunt -->|Rail sense| Verify
  Verify -->|BUS_BLOCK| Buffer[U17]
  FPGA -->|Five raw enables| Buffer
  Buffer --> A
  Buffer --> W
  Buffer --> R
```

## FPGA and configuration

The package source is [Lattice ECP5U-25 pinout, revision 2.0](https://www.latticesemi.com/api/document/download?id=50485).
[The package table](ecp5-25-cabga256.csv) records the ball, function,
bank and alternate function for caBGA256 only. The original download had
SHA-256 `b7ed83dc233a8c340d1e65ed75edff375467a4255ad34b403114d0695287730c`.
The [generated assignment table](fpga-pins.csv) covers all 256 positions.
Blank nets indicate deliberate no-connects. The [LPF](constraints/board.lpf)
reserves 51 user sites. The [board wrapper](rtl/board.v) uses these names.
`make firmware` checks all 51 buffers after placement and routing.

| Resource | Assignment |
| --- | --- |
| Bank 0 | F_A0–11, F_RAS_N, F_CAS_N, F_WE_N and F_CASP_N |
| Bank 1 | WDQ0–7, RDQ0–7, F_DP, F_QP and five RAW_*_OE_N lines |
| Bank 7 | CLK25 on J1 **ball** of U7, Pi SPI clock on K1, host I/O, ARM and status signals |
| Bank 8 | 3.3 V MSPI x1, CFG[2:0] = 010, chip select N8, SCK N9, MOSI T8 and MISO T7 |
| J3 | 3.3 V sense, GND, TCK, TMS, TDI, TDO in numerical order |

The W25Q32JVSSIQ boot flash is separate from Pi SPI. R35 sits in series
with MCLK. R24 pulls PROGRAMN to VCCIO8 independently of regulator PG.
Review [Lattice sysCONFIG §4.6.2](https://www.latticesemi.com/api/document/download?id=50462)
before changing PROGRAMN. A falling edge during initialization can interrupt
configuration. Check the flash package, oscillator enable, boot image and
post-configuration pin behavior on the chosen parts.

## Conversion and load budget

J2 pins 2 and 4 supply PI_5V. The board generates its own 3.3 V.
J2 pins 1 and 17 stay open. Check total input current, connector heating,
voltage drop and inrush for the actual Pi and supply before powering a board.
The module switch protects its downstream branch only. Never apply a second
5 V source to this connected header.

U9–U11 use [TPS62160DGKR](https://www.ti.com/lit/ds/symlink/tps62160.pdf)
with a 0.8 V reference and 100 kΩ low-side resistors. Each design point
uses a 2.2 µH inductor and 22 µF local output capacitor.

| Converter | Upper resistor | Calculated nominal output | Load |
| --- | ---: | ---: | --- |
| U9 | 316 kΩ | 3.328 V | All VCCIO banks, clock, flash, buffers and control |
| U10 | 37.4 kΩ | 1.099 V | Six VCC balls |
| U11 | 210 kΩ | 2.480 V | Two VCCAUX balls after F1 |

U9 PG enables U10 and U11. Their open-drain PG outputs share CORE_AUX_PG.
U19 checks both PG nets. This accounts for PG being high impedance when
a converter is disabled. Validate the ramps against the
[Lattice hardware checklist, sections 2–6](https://www.latticesemi.com/api/document/download?id=50482).
U11 senses before F1. Budget its DC drop and measure ripple at U7.
The 1 A rating per converter is a design limit. Verify FPGA power estimates
with the placed design, inductor saturation, capacitor DC bias, feedback
tolerances and transient response including distributed bypass.

## Module protection and sequencing

1. Hold **GPIO23 low** for shutdown. R37 defaults this permit low. GPIO24
   is PI_RESET_N, a separate user-logic input. An active-high PI_ALLOW
   signal was chosen so a disconnected host defaults off. Prevent Pi pin
   drive into unpowered banks during reset. Check I2C pull-ups on the host.
2. U19 requires PI_ALLOW, IO_PG and CORE_AUX_PG. U15 additionally requires
   DONE and ARM. Only then does SW_EN enable the
   [TPS2553DBVR-1](https://www.ti.com/lit/ds/symlink/tps2553.pdf).
   Use the **-1 latch-off variant**. With 20 kΩ nominal the data sheet
   gives a typical 1.295 A limit and 1.200–1.375 A range before resistor
   tolerance. A sustained overload trips after the internal filter delay.
3. The [INA226](https://www.ti.com/lit/ds/symlink/ina226.pdf) at address
   0x40 measures the drop across R48. Use Kelvin connections. At 1 A the
   20 mΩ shunt drops 20 mV and dissipates 20 mW. VBUS measures the load
   side. The reading includes switch-fed buffer rails and R55. Configure
   ALERT_N in software. Shutdown does not depend on an I2C transaction.
4. U18 requires SW_EN and FAULT_N. Its QUALIFY signal resets U14 whenever
   permission drops. R52/R53 set the [TPS3808G01](https://www.ti.com/lit/ds/symlink/tps3808.pdf)
   falling threshold to approximately 4.58 V. Account for tolerance and
   hysteresis. CT is intentionally open for a nominal 20 ms release delay.
5. U16 asserts BUS_BLOCK unless QUALIFY and MOD_OK are both high. U17
   then goes high impedance and R1–R5 pull all enables inactive. Measure
   pull-up rise times, supervisor delay and rail decay under fault. Route
   RAW_CTRL, RAW_WR, RAW_RD, RAW_DP and RAW_QP enables through U17 only.
6. The wrapper starts disarmed, synchronizes release into CLK25 and
   drops ARM on fault. Require explicit rearming. Toggling SW_EN clears
   the hardware latch, so an automatic retry loop could repeatedly energize
   a faulty module. For normal shutdown, end the cycle and disable outputs
   before removing permission. Verify voltage at J1 and J4 before changing modules.

The logic check evaluates 128 static combinations using net names at the
actual pins of [U15/U19](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf),
[U18](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf),
[U16](https://www.ti.com/lit/ds/symlink/sn74lvc1g00.pdf) and U17. It treats
the voltage threshold and delay as one settled input. It cannot establish
analog margins, switch response, race freedom or physical isolation.

## Before fabrication and bring-up

- Confirm socket fit and orientation, bottom-side Pi header numbering,
  BGA land pattern, oscillator, inductor, bead and switch footprints.
- Verify SPI configuration and actual pin behavior on the board. Review simultaneous switching noise, fanout and timing.
- Test both sockets empty with a current-limited supply and dummy load.
  Capture startup, reset, enable, undervoltage, overload and recovery.
  Measure every rail and verify no signal back-powers an unpowered module.

"""Rev A Pi bench driver. GPIO SPI on the SPI0 pins, with hardware SPI disabled."""
import argparse
import json
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass

from .simm import patterns

CE, MISO, MOSI, SCLK, ALLOW, RESET_N, IRQ = 8, 9, 10, 11, 23, 24, 25
ARM = 0x1053494D4D41524D
OFF = 0x11 << 56


@dataclass(frozen=True)
class Status:
    armed: bool
    online: bool
    busy: bool
    irq: bool
    fault: bool
    error: bool
    mismatch: bool
    alert: bool
    phase: int
    parity: bool
    row: int
    column: int
    actual: int

    @classmethod
    def decode(cls, raw):
        if raw >> 56 != 0x51 or raw & 0x00000F000000FE00:
            raise ValueError(f"Invalid SPI response {raw:016x}")
        flags = [bool(raw & (1 << n)) for n in range(55, 47, -1)]
        return cls(*flags, raw >> 45 & 7, bool(raw >> 44 & 1),
                   raw >> 28 & 4095, raw >> 16 & 4095, raw & 511)


def monitor(bus):
    # INA226 sends MSB first, opposite to SMBus word byte order.
    def reg(number):
        word = bus.read_word_data(0x40, number)
        return (word & 255) << 8 | word >> 8

    if reg(0xfe) != 0x5449 or reg(0xff) >> 4 != 0x226:
        raise OSError("INA226 identity mismatch")
    if reg(0) & 7 != 7:
        raise OSError("INA226 must continuously convert bus and shunt")
    shunt = reg(1)
    if shunt & 0x8000:
        shunt -= 65536
    return dict(bus_mV=reg(2) * 1.25, current_mA=shunt * 0.125)


def hold():
    # A conservative lower bound on each half-period. Linux may extend it.
    end = time.monotonic_ns() + 2000
    while time.monotonic_ns() < end:
        pass


class GPIO:
    def __init__(self, lines, value):
        self.lines, self.value = lines, value

    def set(self, pin, high):
        self.lines.set_value(pin, self.value.ACTIVE if high else self.value.INACTIVE)

    def get(self, pin):
        return self.lines.get_value(pin) == self.value.ACTIVE

    def transfer(self, word):
        result = 0
        self.set(CE, False)
        try:
            for bit in range(63, -1, -1):
                self.set(MOSI, word >> bit & 1)
                hold()
                self.set(SCLK, True)
                result = result << 1 | self.get(MISO)
                hold()
                self.set(SCLK, False)
            hold()
        finally:
            self.set(CE, True)
            hold()
        return result


@contextmanager
def hardware(path, i2c):
    import gpiod
    from gpiod.line import Direction, Value
    from smbus2 import SMBus

    with gpiod.Chip(path) as chip, SMBus(i2c) as bus:
        for pin in (ALLOW, RESET_N, IRQ):
            if chip.get_line_info(pin).name != f"GPIO{pin}":
                raise OSError(f"Check GPIO chip selection for GPIO{pin}")
        with chip.request_lines(consumer="simm-tester", config={
            (ALLOW, RESET_N, SCLK, MOSI): gpiod.LineSettings(
                direction=Direction.OUTPUT, output_value=Value.INACTIVE),
            CE: gpiod.LineSettings(direction=Direction.OUTPUT, output_value=Value.ACTIVE),
            (MISO, IRQ): gpiod.LineSettings(direction=Direction.INPUT),
        }) as lines:
            yield GPIO(lines, Value), bus


class Tester:
    def __init__(self, io, bus):
        self.io, self.bus = io, bus

    def exchange(self, command=0):
        s = Status.decode(self.io.transfer(command))
        if s.fault or s.error or s.alert:
            raise OSError(f"FPGA fault, command error or monitor alert: {s}")
        return s

    @contextmanager
    def session(self, power=False):
        try:
            self.io.set(ALLOW, False)
            self.io.set(RESET_N, False)
            time.sleep(.001)
            self.io.set(RESET_N, True)
            time.sleep(.001)
            initial = self.exchange()
            if initial != Status.decode(0x51 << 56) or self.io.get(IRQ):
                raise OSError("Expected idle, disarmed FPGA after reset")
            reading = monitor(self.bus)
            if reading["bus_mV"] > 100:
                raise OSError(f"Unexpected socket voltage while disarmed: {reading}")
            if power:
                self.io.set(ALLOW, True)
                self.exchange(ARM)
                deadline = time.monotonic() + .25
                while True:
                    s = self.exchange()
                    if not s.armed or time.monotonic() >= deadline:
                        raise TimeoutError("Power qualification failed")
                    if s.online:
                        break
                    time.sleep(.001)
                reading = self.check_power()
            yield reading
            if power:
                self.exchange(OFF)
                self.io.set(ALLOW, False)
                s = self.exchange()
                if s.armed or s.online or s.busy:
                    raise OSError("OFF was not acknowledged")
        finally:
            # A failed SPI transaction must never prevent hardware shutdown.
            try:
                self.io.set(ALLOW, False)
            finally:
                self.io.set(RESET_N, False)

    def check_power(self):
        sample = monitor(self.bus)
        if not 4580 <= sample["bus_mV"] <= 5250 or not -10 <= sample["current_mA"] <= 1000:
            raise OSError(f"Module supply outside bench limits: {sample}")
        return sample

    def execute(self, command, timeout=10):
        # Clear stale completion before submitting a new transaction.
        s = self.exchange(1 << 56)
        if s.busy or not (s.armed and s.online):
            raise OSError("Module offline or controller busy")
        s = self.exchange()
        if s.irq or self.io.get(IRQ) or not s.online:
            raise OSError("Unexpected controller state after ACK")
        self.exchange(command)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            s = self.exchange()
            if not s.online or not s.armed:
                raise OSError("Power lost during transaction")
            if s.irq and not s.busy:
                if not self.io.get(IRQ) or s.parity != bool(command & 512):
                    raise OSError("IRQ or word width disagrees with FPGA response")
                self.check_power()
                return s
            self.check_power()
            time.sleep(.005)
        raise TimeoutError("FPGA completion timeout")

    def word(self, row, column, parity=False, value=None):
        if not (0 <= row < 4096 and 0 <= column < 4096):
            raise ValueError("Invalid row or column")
        if value is not None and not 0 <= value < (512 if parity else 256):
            raise ValueError("Invalid word")
        op = 0x20 if value is None else 0x21
        s = self.execute(op << 56 | row << 28 | column << 16 | parity << 9 | (value or 0))
        if (s.row, s.column) != (row, column) or s.mismatch:
            raise OSError("Unexpected word response")
        if value is None:
            return s.actual

    def sweep(self, words, parity):
        if not 1 <= words <= 262144:
            raise ValueError("Sweep length outside 256 KiB geometry")
        s = self.execute(0x30 << 56 | (words-1) << 16 | parity << 9)
        phases = list(patterns(262144, 9 if parity else 8))
        index = s.row * 512 + s.column
        if s.column >= 512 or index >= words or s.phase >= len(phases):
            raise OSError("Unexpected sweep position")
        name, pattern = phases[s.phase]
        expected = pattern(index)
        if (expected != s.actual) != s.mismatch or (
                not s.mismatch and (index != words-1 or s.phase != len(phases)-1)):
            raise OSError("Inconsistent sweep result")
        return dict(status="fail" if s.mismatch else "pass", phase=name, address=index,
                    expected=expected, actual=s.actual, mask=expected ^ s.actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "sweep"))
    parser.add_argument("--chip", required=True, help="GPIO chip for the 40-pin header")
    parser.add_argument("--i2c", type=int, default=1)
    parser.add_argument("--words", type=int, default=262144)
    parser.add_argument("--parity", action="store_true")
    parser.add_argument("--destructive", action="store_true")
    args = parser.parse_args()
    powered = args.action == "sweep"
    if powered != args.destructive or not 1 <= args.words <= 262144:
        parser.error("Only sweep requires --destructive. Specify 1 to 262144 words.")
    try:
        with hardware(args.chip, args.i2c) as (io, bus):
            tester = Tester(io, bus)
            with tester.session(powered) as initial:
                result = tester.sweep(args.words, args.parity) if powered else dict(
                    status="disarmed", fpga=asdict(tester.exchange()))
                result["initial"] = initial
                if powered:
                    result.update(words_requested=args.words, width=9 if args.parity else 8,
                                  final=tester.check_power())
    except (ImportError, OSError, ValueError, RuntimeError) as exc:
        parser.exit(2, f"Bench driver stopped: {exc}\n")
    print(json.dumps(result, indent=2))
    return int(result["status"] == "fail")


if __name__ == "__main__":
    raise SystemExit(main())

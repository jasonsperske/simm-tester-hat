"""Run destructive memory test patterns against a simulated module."""
import argparse
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Failure:
    phase: str
    address: int
    expected: int
    actual: int

    @property
    def mask(self):
        return self.expected ^ self.actual


class Memory:
    def __init__(self, words, width, stuck_low=0, alias_mask=0):
        if words < 1 or width < 1:
            raise ValueError("Geometry must be positive")
        if not 0 <= stuck_low < 1 << width or not 0 <= alias_mask < words:
            raise ValueError("Fault mask outside geometry")
        self.words = words
        self.width = width
        self.stuck_low = stuck_low
        self.alias_mask = alias_mask
        self.data = [0] * words

    def write(self, address, value):
        self.data[address & ~self.alias_mask] = value & ~self.stuck_low

    def read(self, address):
        return self.data[address & ~self.alias_mask]


def patterns(words, width):
    mask = (1 << width) - 1
    yield "zeros", lambda address: 0
    yield "ones", lambda address: mask
    alternating = sum(1 << bit for bit in range(0, width, 2))
    yield "checkerboard", lambda address: alternating if address % 2 else mask ^ alternating
    yield "inverse", lambda address: mask ^ alternating if address % 2 else alternating
    # Cover high address bits even when the address is wider than a word.
    for shift in range(0, (words - 1).bit_length(), width):
        yield f"address-{shift}", lambda address, s=shift: (address >> s) & mask


def diagnose(memory):
    """Write each entire pattern before reading so aliases remain visible."""
    for phase, pattern in patterns(memory.words, memory.width):
        for address in range(memory.words):
            memory.write(address, pattern(address))
        for address in range(memory.words):
            expected = pattern(address)
            actual = memory.read(address)
            if actual != expected:
                return Failure(phase, address, expected, actual)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--words", type=int, default=1024)
    parser.add_argument("--width", type=int, default=8)
    for flag in ("--stuck-low", "--alias-mask"):
        parser.add_argument(flag, type=lambda value: int(value, 0), default=0)
    args = parser.parse_args()
    if not 1 <= args.words <= 2**24 or not 1 <= args.width <= 64:
        parser.error("Use 1 to 16777216 words and 1 to 64 bits")
    try:
        memory = Memory(**vars(args))
    except ValueError as error:
        parser.error(str(error))
    failure = diagnose(memory)
    if failure:
        print(f"SIM FAIL {failure.phase} address={failure.address:#x} "
              f"expected={failure.expected:#x} actual={failure.actual:#x} "
              f"xor={failure.mask:#x}")
        return 1
    print(f"SIM PASS {memory.words} words x {memory.width} bits")
    return 0


if __name__ == "__main__":
    sys.exit(main())

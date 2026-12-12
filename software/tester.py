"""Probe a synthetic 30-pin module, then test sampled or full memory."""
import argparse
import json
import time
from array import array
from dataclasses import asdict

if __package__:
    from .simm import diagnose
else:
    from simm import diagnose

# Candidate row and column geometries, ordered by capacity in KiB.
GEOMETRIES = {256 << i: (9 + (i + 1) // 2, 9 + i // 2) for i in range(7)}


class Module:
    def __init__(self, kib, parity, stuck_low=0, row_mask=0, col_mask=0):
        rows, cols = GEOMETRIES[kib]
        self.rows = ((1 << rows) - 1) & ~row_mask
        self.cols = ((1 << cols) - 1) & ~col_mask
        self.shift = cols
        self.cells = array("H", [0]) * (kib * 1024)
        self.parity = parity
        self.stuck_low = stuck_low

    def index(self, row, col):
        return ((row & self.rows) << self.shift) | (col & self.cols)

    def write(self, row, col, dq, dp):
        self.cells[self.index(row, col)] = (dq | (dp << 8)) & ~self.stuck_low

    def read(self, row, col):
        value = self.cells[self.index(row, col)]
        return value & 255, (value >> 8 if self.parity else None)


def probe(module):
    """Return observable address masks. A missing bit can also be a fault."""
    masks = [0, 0]
    for axis in range(2):
        for bit in range(12):
            target = [0, 0]
            target[axis] = 1 << bit
            for first in (0x55, 0xaa):
                module.write(0, 0, first, 0)
                module.write(*target, first ^ 255, 1)
                if module.read(0, 0)[0] != first:
                    break
            else:
                masks[axis] |= 1 << bit
    samples = []
    for dp in (0, 1, 1, 0):
        module.write(0, 0, 0x55, dp)
        samples.append(module.read(0, 0)[1])
    parity = "responsive" if samples == [0, 1, 1, 0] else (
        "absent" if samples == [None] * 4 else "fault")
    return masks, parity


class View:
    def __init__(self, module, kib, width, quick):
        self.module = module
        self.width = width
        self.cols = GEOMETRIES[kib][1]
        size = kib * 1024
        self.addresses = range(size)
        if quick:
            self.addresses = sorted({0, size - 1} | {
                base ^ (1 << bit) for base in (0, size - 1)
                for bit in range(size.bit_length() - 1)})
        self.words = len(self.addresses)

    def split(self, index):
        return divmod(self.addresses[index], 1 << self.cols)

    def write(self, address, value):
        self.module.write(*self.split(address), value & 255, value >> 8)

    def read(self, address):
        dq, qp = self.module.read(*self.split(address))
        return dq | ((qp or 0) << 8)


def run(module, quick=False, force_kib=None):
    start = time.monotonic()
    masks, parity = probe(module)
    detected = next((k for k, dims in GEOMETRIES.items()
                     if [(1 << d) - 1 for d in dims] == masks), None)
    kib = force_kib or detected
    result = dict(mode="simulation", quick=quick, row_mask=masks[0],
                  column_mask=masks[1], parity=parity, candidate_kib=detected,
                  forced_kib=force_kib, words_tested=0, status="ambiguous",
                  failure=None)
    if kib:
        view = View(module, kib, 8 if parity == "absent" else 9, quick)
        failure = diagnose(view)
        result["status"] = "fail" if failure or parity == "fault" else "pass"
        if failure:
            record = asdict(failure)
            record.update(address=view.addresses[failure.address], mask=failure.mask)
            result["failure"] = record
        else:
            result["words_tested"] = view.words
    result["elapsed_s"] = round(time.monotonic() - start, 6)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulate-kib", type=int, choices=GEOMETRIES, required=True)
    parser.add_argument("--force-kib", type=int, choices=GEOMETRIES)
    parser.add_argument("--parity", action="store_true")
    parser.add_argument("--quick", action="store_true")
    for flag in ("--stuck-low", "--row-mask", "--col-mask"):
        parser.add_argument(flag, type=lambda x: int(x, 0), default=0)
    args = parser.parse_args()
    if not (0 <= args.stuck_low < (512 if args.parity else 256)
            and 0 <= args.row_mask < 4096 and 0 <= args.col_mask < 4096):
        parser.error("Fault masks must fit the simulated bus")
    module = Module(args.simulate_kib, args.parity, args.stuck_low,
                    args.row_mask, args.col_mask)
    result = run(module, args.quick, args.force_kib)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())

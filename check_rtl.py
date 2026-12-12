"""Compare every RTL vector to the software model on small address spaces."""
import subprocess
import tempfile
from pathlib import Path

from software.simm import patterns


def check(bits, width, binary):
    subprocess.run(["iverilog", "-Wall", "-s", "pattern_tb",
                    f"-Ppattern_tb.A={bits}", f"-Ppattern_tb.D={width}",
                    "-o", binary, "hardware/rtl/pattern.v", "tests/pattern_tb.v"],
                   check=True)
    output = subprocess.check_output(["vvp", binary], text=True).splitlines()
    vectors = iter(output)
    for phase, pattern in patterns(1 << bits, width):
        for address in range(1 << bits):
            actual = next(vectors)
            if int(actual, 16) != pattern(address):
                raise ValueError(f"{phase} at {address}: got {actual}, expected {pattern(address):x}")
    if next(vectors, None) is not None:
        raise ValueError("Unexpected trailing vectors")
    print(f"{bits} address bits, {width} data bits: {len(output)} vectors passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for geometry in [(10, 8), (10, 9), (6, 32), (6, 36), (4, 1)]:
            check(*geometry, Path(tmp) / "pattern_tb")

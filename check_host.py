"""Drive the actual board simulation through the Python bench driver."""
import subprocess

from software.pi import ALLOW, IRQ, Tester
from test_pi import Sensor


class Bridge:
    irq = powered = inject = False

    def __init__(self, proc):
        self.proc = proc

    def set(self, pin, high):
        if pin == ALLOW:
            self.allow = high

    def get(self, pin):
        assert pin == IRQ
        return self.irq

    def transfer(self, word):
        print(f"{word:016x} {int(self.inject)}", file=self.proc.stdin, flush=True)
        line = self.proc.stdout.readline()
        if not line.startswith("reply "):
            raise RuntimeError(f"Simulation failed: {line}")
        _, status, irq, arm = line.split()
        self.irq = irq == "1"
        self.powered = arm == "1"
        assert not self.powered or self.allow
        return int(status, 16)


with subprocess.Popen(["vvp", "build/board_tb", "+host"], text=True,
                      stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
    io = Bridge(proc)
    sensor = Sensor()
    def sample(address, register):
        sensor.powered = io.powered
        return sensor.read_word_data(address, register)
    io.read_word_data = sample
    tester = Tester(io, io)
    try:
        with tester.session(True):
            tester.word(1, 7, True, 0x1a5)
            assert tester.word(1, 7, True) == 0x1a5
            assert tester.sweep(8, False)["status"] == "pass"
            assert tester.sweep(8, True)["status"] == "pass"
            io.inject = True
            result = tester.sweep(8, True)
            assert (result["status"], result["address"], result["mask"]) == ("fail", 3, 256)
        assert not io.powered and not io.allow
    finally:
        proc.stdin.close()
        proc.wait(timeout=3)
    assert proc.returncode == 0
    print("PASS: Pi driver to board RTL, x9 word, x8/x9 sweeps, bit fault and OFF")

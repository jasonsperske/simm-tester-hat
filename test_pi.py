"""Hardware-independent checks for Pi transaction handling and shutdown."""
import unittest
from unittest.mock import Mock

from software.pi import ALLOW, ARM, CE, GPIO, MISO, MOSI, RESET_N, SCLK
from software.pi import Status, Tester, monitor


class Sensor:
    def __init__(self, powered=False):
        self.powered = powered

    def read_word_data(self, address, number):
        assert address == 0x40
        value = {0xfe: 0x5449, 0xff: 0x2261, 0: 0x4127, 1: 0xfffe,
                 2: 4000 if self.powered else 0}[number]
        return (value & 255) << 8 | value >> 8


class DriverTests(unittest.TestCase):
    def test_registers(self):
        self.assertEqual(monitor(Sensor(True)), {"bus_mV": 5000, "current_mA": -.25})
        with self.assertRaises(OSError):
            monitor(Mock(read_word_data=Mock(return_value=0)))
        for raw in (0, 0x5100000000000200, 0x5100010000000000):
            with self.assertRaises(ValueError):
                Status.decode(raw)

    def test_wire_order(self):
        lines = Mock()
        value = Mock(ACTIVE=1, INACTIVE=0)
        sample = 0x51d01000000501a5
        lines.get_value.side_effect = [sample >> n & 1 for n in reversed(range(64))]
        self.assertEqual(GPIO(lines, value).transfer(ARM), sample)
        pins = [c.args for c in lines.set_value.call_args_list]
        self.assertEqual(pins[0], (CE, 0))
        self.assertEqual(pins[-1], (CE, 1))
        for n in range(64):
            self.assertEqual(pins[1+3*n:4+3*n], [
                (MOSI, ARM >> (63-n) & 1), (SCLK, 1), (SCLK, 0)])
        self.assertEqual([c.args for c in lines.get_value.call_args_list], [(MISO,)] * 64)

    def test_fail_closed(self):
        for exception in (OSError(), KeyboardInterrupt(), TimeoutError()):
            io = Mock()
            io.get.return_value = False
            io.transfer.side_effect = [0x51 << 56, exception]
            with self.assertRaises(type(exception)), Tester(io, Sensor()).session(True):
                self.fail("Should not have armed")
            self.assertEqual([c.args for c in io.set.call_args_list[-2:]],
                             [(ALLOW, False), (RESET_N, False)])

    def test_off_voltage(self):
        io = Mock()
        io.transfer.return_value = 0x51 << 56
        io.get.return_value = False
        for powered in (False, True):
            io.transfer.reset_mock()
            with self.assertRaises(OSError), Tester(io, Sensor(True)).session(powered):
                self.fail("Should refuse back-power")
            io.transfer.assert_called_once_with(0)

    def test_no_power_check(self):
        io = Mock()
        io.transfer.return_value = 0x51 << 56
        io.get.return_value = False
        with Tester(io, Sensor()).session():
            pass
        self.assertNotIn((ALLOW, True), [c.args for c in io.set.call_args_list])
        io.transfer.assert_called_once_with(0)

    def test_qualification_fault(self):
        io = Mock()
        io.get.return_value = False
        io.transfer.side_effect = [0x51 << 56, 0x51 << 56, 0x5118 << 48]
        with self.assertRaises(OSError), Tester(io, Sensor()).session(True):
            self.fail("Fault should abort")
        self.assertEqual([c.args for c in io.transfer.call_args_list], [(0,), (ARM,), (0,)])
        self.assertEqual(io.set.call_args.args, (RESET_N, False))

    def test_busy_timeout(self):
        io = Mock()
        io.get.return_value = False
        io.transfer.return_value = 0x51c0 << 48
        with self.assertRaises(TimeoutError):
            Tester(io, Sensor(True)).execute(0x20 << 56, timeout=0)

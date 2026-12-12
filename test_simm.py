import unittest

from software.simm import Failure, Memory, diagnose, patterns


class Diagnostics(unittest.TestCase):
    def test_clean(self):
        for width in (1, 8, 9, 32, 36):
            for words in (1, 17, 1024):
                with self.subTest(width=width, words=words):
                    self.assertIsNone(diagnose(Memory(words, width)))

    def test_stuck(self):
        self.assertEqual(diagnose(Memory(64, 9, stuck_low=0x101)),
                         Failure("ones", 0, 0x1ff, 0xfe))

    def test_high_alias(self):
        self.assertEqual(diagnose(Memory(1024, 8, alias_mask=512)),
                         Failure("address-8", 0, 0, 2))

    def test_checkerboard(self):
        phases = dict(patterns(4, 8))
        self.assertEqual([phases["checkerboard"](a) for a in range(4)],
                         [0xaa, 0x55, 0xaa, 0x55])
        self.assertEqual(phases["inverse"](0), 0x55)

    def test_invalid_geometry(self):
        for args in [(0, 8), (4, 0), (4, 8, 256), (4, 8, 0, 4)]:
            with self.assertRaises(ValueError):
                Memory(*args)


class ProbeTests(unittest.TestCase):
    def test_geometries(self):
        from software.tester import GEOMETRIES, Module, run
        for kib in GEOMETRIES:
            for parity in (True, False):
                with self.subTest(kib=kib, parity=parity):
                    report = run(Module(kib, parity), quick=True)
                    self.assertEqual(report["candidate_kib"], kib)
                    self.assertEqual(report["parity"], "responsive" if parity else "absent")
                    self.assertEqual(report["status"], "pass")

    def test_parity_fault(self):
        from software.tester import Module, run
        report = run(Module(256, True, stuck_low=256), quick=True)
        self.assertEqual(report["parity"], "fault")
        self.assertEqual(report["failure"]["mask"], 256)

    def test_alias_and_override(self):
        from software.tester import Module, run
        module = Module(512, False, row_mask=512)
        self.assertEqual(run(module, quick=True)["candidate_kib"], 256)
        report = run(module, quick=True, force_kib=512)
        self.assertEqual(report["status"], "fail")
        self.assertEqual(report["failure"]["address"], 0)

    def test_missing_inner_column(self):
        from software.tester import Module, run
        report = run(Module(1024, True, col_mask=4), quick=True)
        self.assertEqual(report["status"], "ambiguous")
        self.assertIsNone(report["candidate_kib"])

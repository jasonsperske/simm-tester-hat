import unittest

from simm import Failure, Memory, diagnose, patterns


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

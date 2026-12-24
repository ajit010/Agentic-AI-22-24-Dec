import unittest
from latency import classify


class LatencyTests(unittest.TestCase):
    def test_below(self):
        self.assertEqual(classify(1999), "OK")

    def test_boundary(self):
        self.assertEqual(classify(2000), "OK")

    def test_above(self):
        self.assertEqual(classify(2000.01), "SLOW")

    def test_zero_elapsed(self):
        self.assertEqual(classify(0), "OK")

    def test_custom_limit(self):
        self.assertEqual(classify(51, 50), "SLOW")

    def test_invalid_reading(self):
        for value in (None, -1, "2000", True, float("nan"), float("inf")):
            with self.subTest(value=value):
                self.assertEqual(classify(value), "UNKNOWN")

    def test_invalid_limit(self):
        for value in (None, 0, -1, False, "50", float("inf"), float("nan")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    classify(100, value)

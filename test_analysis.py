"""Lightweight unit tests for MUDVOL-AI numerical helpers."""
import unittest
import numpy as np
from run_analysis import reflectance, safe_ratio

class TestSpectralHelpers(unittest.TestCase):
    def test_reflectance_dn_scaling(self):
        x = np.array([1000, 5000, 10000], dtype=np.float32)
        y = reflectance(x)
        self.assertTrue(np.allclose(y, [0.1, 0.5, 1.0]))

    def test_reflectance_already_scaled(self):
        x = np.array([0.1, 0.2, 0.4], dtype=np.float32)
        self.assertTrue(np.allclose(reflectance(x), x))

    def test_reflectance_all_zero(self):
        x = np.zeros(4, dtype=np.float32)
        self.assertTrue(np.array_equal(reflectance(x), x))

    def test_normalized_difference(self):
        a = np.array([0.8, 0.2], dtype=np.float32)
        b = np.array([0.2, 0.2], dtype=np.float32)
        y = safe_ratio(a, b)
        self.assertAlmostEqual(float(y[0]), 0.6 / 1.0, places=6)
        self.assertAlmostEqual(float(y[1]), 0.0, places=6)

    def test_zero_denominator_returns_nan(self):
        y = safe_ratio(np.array([1.0]), np.array([-1.0]))
        self.assertTrue(np.isnan(y[0]))

if __name__ == "__main__":
    unittest.main()

import unittest
import numpy as np

from mudvol.radiometry import reflectance, safe_ratio


class TestRadiometricCorrection(unittest.TestCase):

    def test_pb511_offset_correction(self):
        dn = np.array([1000, 2000, 5000, 10000], dtype=np.uint16)
        result = reflectance(dn)
        expected = np.array([0.0, 0.1, 0.4, 0.9], dtype=np.float32)
        np.testing.assert_allclose(result, expected, atol=1e-6)

    def test_nodata_remains_invalid(self):
        dn = np.array([0, 1500, 3000], dtype=np.uint16)
        result = reflectance(dn)
        self.assertTrue(np.isnan(result[0]))
        self.assertAlmostEqual(float(result[1]), 0.05, places=6)

    def test_output_is_float32(self):
        result = reflectance(np.array([2000, 4000], dtype=np.uint16))
        self.assertEqual(result.dtype, np.float32)

    def test_normalized_difference(self):
        a = np.array([0.6, 0.4], dtype=np.float32)
        b = np.array([0.2, 0.2], dtype=np.float32)
        result = safe_ratio(a, b)
        np.testing.assert_allclose(result, [0.5, 1/3], atol=1e-6)

    def test_zero_denominator(self):
        result = safe_ratio(
            np.array([0.0]),
            np.array([0.0])
        )
        self.assertTrue(np.isnan(result[0]))


if __name__ == "__main__":
    unittest.main()

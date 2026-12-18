import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_origin

from mudvol.audit import audit_outputs
from mudvol.pipeline import Config, run
from mudvol.radiometry import compute_indices, reflectance, safe_ratio

H = W = 40
DATES = {"2024": "20240802", "2025": "20250827"}


def _write(path, arr, dtype="uint16"):
    profile = dict(driver="GTiff", height=H, width=W, count=1, dtype=dtype, crs="EPSG:32639",
                   transform=from_origin(500000, 4400000, 10, 10), nodata=0)
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(arr.astype(dtype), 1)


def make_scenes(raw: Path, cloud_2025=True, drop_band=None, seed=0):
    """Two synthetic dates: left half 'wet/dark', right half 'dry/bright', shifted in 2025."""
    rng = np.random.default_rng(seed)
    base = np.where(np.arange(W)[None, :] < W // 2, 0.05, 0.25) * np.ones((H, W))
    for key, date in DATES.items():
        shift = 0.0 if key == "2024" else 0.04 * (np.arange(H)[:, None] > H // 2)
        for band, gain in {"B02": 0.8, "B03": 0.9, "B04": 1.0, "B08": 1.3, "B11": 1.5}.items():
            if band == drop_band:
                continue
            refl = base * gain + shift + rng.normal(0, 0.005, (H, W)) + 0.05
            _write(raw / f"S2_{date}_{band}.tif", np.clip(refl * 10000 + 1000, 1, 65000))
        scl = np.full((H, W), 4, dtype=np.uint8)
        if key == "2025" and cloud_2025:
            scl[:8, :8] = 9  # cloud
        _write(raw / f"S2_{date}_SCL.tif", scl, dtype="uint8")


class TestIndices(unittest.TestCase):
    def test_all_four_indices_values(self):
        b = {k: np.array([v], dtype=np.float32) for k, v in
             {"B02": 0.1, "B03": 0.2, "B04": 0.3, "B08": 0.5, "B11": 0.4}.items()}
        idx = compute_indices(b)
        self.assertAlmostEqual(float(idx["NDVI"][0]), (0.5 - 0.3) / 0.8, places=6)
        self.assertAlmostEqual(float(idx["NDWI"][0]), (0.2 - 0.5) / 0.7, places=6)
        self.assertAlmostEqual(float(idx["NDMI"][0]), (0.5 - 0.4) / 0.9, places=6)
        self.assertAlmostEqual(float(idx["BSI"][0]), ((0.4 + 0.3) - (0.5 + 0.1)) / ((0.4 + 0.3) + (0.5 + 0.1)), places=6)

    def test_missing_swir_drops_moisture_indices(self):
        b = {k: np.array([0.2], dtype=np.float32) for k in ("B02", "B03", "B04", "B08")}
        self.assertEqual(set(compute_indices(b)), {"NDVI", "NDWI"})

    def test_pb04_vs_legacy_offset(self):
        dn = np.array([2000])
        self.assertAlmostEqual(float(reflectance(dn)[0]), 0.1, places=6)
        self.assertAlmostEqual(float(reflectance(dn, offset=0)[0]), 0.2, places=6)

    def test_integer_input_ratio(self):
        r = safe_ratio(np.array([3]), np.array([1]))
        self.assertAlmostEqual(float(r[0]), 0.5, places=6)


class TestPipeline(unittest.TestCase):
    def _run(self, tmp, **kw):
        raw, out = Path(tmp) / "raw", Path(tmp) / "out"
        raw.mkdir()
        make_scenes(raw, **kw)
        meta = run(Config(raw_dir=raw, out_dir=out, dates=DATES, nominal_dates=None))
        return meta, out

    def test_end_to_end_and_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            meta, out = self._run(tmp)
            self.assertEqual(meta["common_valid_pixels"], H * W - 64)  # 8x8 cloud removed
            self.assertEqual(meta["kmeans"]["n_clusters"], 3)
            self.assertIn("NDVI", meta["available_indices"])
            failed = [r for r in audit_outputs(out) if not r[1]]
            self.assertEqual(failed, [])
            with rasterio.open(out / "change_clusters.tif") as ds:
                cm = ds.read(1)
            self.assertTrue((cm[:8, :8] == 0).all(), "cloud pixels must stay unclustered")

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            _, o1 = self._run(t1)
            _, o2 = self._run(t2)
            a = pd.read_csv(o1 / "cluster_statistics.csv")
            b = pd.read_csv(o2 / "cluster_statistics.csv")
            pd.testing.assert_frame_equal(a, b)

    def test_missing_required_band_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                self._run(tmp, drop_band="B04")

    def test_missing_optional_bands_degrades_gracefully(self):
        with tempfile.TemporaryDirectory() as tmp:
            meta, _ = self._run(tmp, drop_band="B11")
            self.assertNotIn("NDMI", meta["available_indices"])
            self.assertNotIn("BSI", meta["available_indices"])

    def test_audit_detects_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, out = self._run(tmp)
            p = out / "analysis_metadata.json"
            m = json.loads(p.read_text())
            m["clustered_pixels"] += 1
            p.write_text(json.dumps(m))
            self.assertTrue(any(not ok for _, ok, _ in audit_outputs(out)))


if __name__ == "__main__":
    unittest.main()

"""Radiometric conversion and spectral indices (pure NumPy, unit-testable)."""
from __future__ import annotations

import numpy as np

# Processing Baseline >= 04.00 adds a +1000 DN offset to L2A BOA reflectance.
BOA_OFFSET_PB04 = 1000.0
REFLECTANCE_SCALE = 10000.0


def reflectance(arr: np.ndarray, offset: float = BOA_OFFSET_PB04) -> np.ndarray:
    """Convert Sentinel-2 L2A DN to BOA reflectance: (DN - offset) / 10000.

    Pass ``offset=0`` for Processing Baseline < 04.00. DN <= 0 is NoData -> NaN.
    """
    arr = np.asarray(arr, dtype=np.float32)
    result = (arr - np.float32(offset)) / np.float32(REFLECTANCE_SCALE)
    result[arr <= 0] = np.nan
    return result.astype(np.float32, copy=False)


def safe_ratio(a, b) -> np.ndarray:
    """Normalised difference (a - b) / (a + b); NaN where the denominator ~ 0."""
    dtype = np.result_type(np.asarray(a).dtype, np.float32)
    a = np.asarray(a, dtype=dtype)
    b = np.asarray(b, dtype=dtype)
    den = a + b
    return np.divide(a - b, den, out=np.full(a.shape, np.nan, dtype=dtype),
                     where=np.abs(den) > 1e-8)


def compute_indices(bands: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """NDVI, McFeeters NDWI, NDMI and BSI from whichever bands are present.

    NDVI/NDWI need B08; NDMI/BSI need B08 and B11.
    """
    out: dict[str, np.ndarray] = {}
    if "B08" in bands:
        out["NDVI"] = safe_ratio(bands["B08"], bands["B04"])
        out["NDWI"] = safe_ratio(bands["B03"], bands["B08"])
    if "B08" in bands and "B11" in bands:
        out["NDMI"] = safe_ratio(bands["B08"], bands["B11"])
        swir_red = bands["B11"] + bands["B04"]
        nir_blue = bands["B08"] + bands["B02"]
        out["BSI"] = safe_ratio(swir_red, nir_blue)
    return out

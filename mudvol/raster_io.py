"""Raster discovery and alignment."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import Resampling, reproject


def locate(raw_dir: Path, date: str, band: str, inventory: Path | None = None) -> Path | None:
    """Find the raster for ``date`` (YYYYMMDD) and ``band``.

    If a scene inventory CSV exists, every band is tied to the same STAC item
    so scenes from one date are never silently mixed.
    """
    raw_dir = Path(raw_dir)
    if inventory is not None and Path(inventory).exists():
        try:
            selected = pd.read_csv(inventory)
            date_iso = f"{date[:4]}-{date[4:6]}-{date[6:]}"
            rows = selected[selected["date"].astype(str) == date_iso]
            if not rows.empty:
                exact = raw_dir / f"{rows.iloc[0]['item_id']}_{band}.tif"
                return exact if exact.exists() else None
        except (KeyError, ValueError, pd.errors.ParserError):
            pass
    found = sorted(raw_dir.glob(f"*{date}*{band}.tif"))
    return found[0] if found else None


def read_aligned(path: Path, reference: dict, categorical: bool = False):
    """Reproject a raster onto ``reference`` grid. Returns (array, valid_mask)."""
    with rasterio.open(path) as src:
        arr = np.zeros((reference["height"], reference["width"]), dtype=np.float32)
        reproject(
            source=rasterio.band(src, 1), destination=arr,
            src_transform=src.transform, src_crs=src.crs, src_nodata=src.nodata,
            dst_transform=reference["transform"], dst_crs=reference["crs"], dst_nodata=0,
            resampling=Resampling.nearest if categorical else Resampling.bilinear,
        )
        mask = np.zeros(arr.shape, dtype=np.uint8)
        reproject(
            source=src.read_masks(1), destination=mask,
            src_transform=src.transform, src_crs=src.crs,
            dst_transform=reference["transform"], dst_crs=reference["crs"],
            resampling=Resampling.nearest,
        )
    valid = (mask > 0) & np.isfinite(arr) & (arr > 0)
    return arr, valid

"""Consistency audit: do archived outputs agree with each other?

This addresses the checklist item "verify all reported values against archived
outputs". It checks internal consistency only; it cannot validate geology.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

REQUIRED_FILES = ("analysis_metadata.json", "cluster_statistics.csv", "geospatial_analysis.csv",
                  "data_quality.csv", "index_change.csv", "common_mask.tif", "change_clusters.tif")


def audit_outputs(out_dir: Path) -> list[tuple[str, bool, str]]:
    """Return a list of (check name, passed, detail)."""
    out = Path(out_dir)
    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = ""):
        results.append((name, bool(ok), detail))

    missing = [f for f in REQUIRED_FILES if not (out / f).exists()]
    check("required output files present", not missing, f"missing: {missing}" if missing else "")
    if missing:
        return results

    meta = json.loads((out / "analysis_metadata.json").read_text(encoding="utf-8"))
    clusters = pd.read_csv(out / "cluster_statistics.csv")
    geo = pd.read_csv(out / "geospatial_analysis.csv")
    with rasterio.open(out / "common_mask.tif") as ds:
        mask = ds.read(1)
        shape, res = (ds.height, ds.width), ds.res
    with rasterio.open(out / "change_clusters.tif") as ds:
        cmap = ds.read(1)
        cshape = (ds.height, ds.width)

    check("raster shapes agree with metadata", shape == cshape == tuple(meta["shape"]),
          f"{shape} / {cshape} / {meta['shape']}")
    check("common mask pixels == metadata common_valid_pixels",
          int((mask > 0).sum()) == meta["common_valid_pixels"],
          f"{int((mask > 0).sum())} vs {meta['common_valid_pixels']}")
    check("clustered pixels in raster == metadata clustered_pixels",
          int((cmap > 0).sum()) == meta["clustered_pixels"],
          f"{int((cmap > 0).sum())} vs {meta['clustered_pixels']}")
    check("cluster statistics sum == clustered pixels",
          int(clusters["pixels"].sum()) == meta["clustered_pixels"])
    check("cluster percentages sum to ~100", abs(clusters["percentage"].sum() - 100) < 0.1,
          f"{clusters['percentage'].sum():.2f}")
    check("clusters only inside common mask", not bool(((cmap > 0) & (mask == 0)).any()))
    per_cluster_ok = all(int((cmap == int(r.cluster)).sum()) == int(r.pixels)
                         for r in clusters.itertuples())
    check("per-cluster pixel counts match raster", per_cluster_ok)
    px_area_ha = abs(res[0] * res[1]) / 10000
    area_ok = all(abs(r.area_hectares - r.pixels * px_area_ha) < 1e-3 for r in geo.itertuples())
    check("hectares == pixels x pixel area", area_ok)
    check("interpretation guardrail present",
          "not validated" in meta.get("interpretation", "").lower())
    return results

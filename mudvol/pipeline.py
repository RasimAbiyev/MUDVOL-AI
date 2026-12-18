"""Two-date Sentinel-2 spectral-change pipeline (refactor of run_analysis.py).

Numerical behaviour is unchanged from v2.1: same masks, features, scaling and
K-Means settings. Clusters are spectral groups, not validated mudflow labels.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from scipy import ndimage
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from . import __version__
from .radiometry import compute_indices, reflectance
from .raster_io import locate, read_aligned

REQUIRED = ("B02", "B03", "B04")
OPTIONAL = ("B08", "B11", "SCL")
CLEAR_SCL = (4, 5, 6)  # vegetation, not-vegetated, water; excludes cloud/shadow/snow
MIN_PIXELS = 10
INTERPRETATION = ("Unsupervised spectral groups only; not validated mudflow "
                  "detection or displacement measurement.")


@dataclass
class Config:
    raw_dir: Path
    out_dir: Path
    dates: dict[str, str] = field(default_factory=lambda: {"2024": "20240802", "2025": "20250827"})
    nominal_dates: dict[str, str] | None = field(
        default_factory=lambda: {"2024": "2024-08-05", "2025": "2025-08-30"})
    inventory: Path | None = None
    study_area: str = "Goturdag, Azerbaijan"
    n_clusters: int = 3
    random_state: int = 42
    n_init: int = 20
    clear_scl: tuple[int, ...] = CLEAR_SCL

    @property
    def keys(self) -> tuple[str, str]:
        ks = list(self.dates)
        if len(ks) != 2:
            raise ValueError("Exactly two acquisition dates are required.")
        return ks[0], ks[1]


def _iso(d: str) -> str:
    return f"{d[:4]}-{d[4:6]}-{d[6:]}"


def load_scene(cfg: Config, key: str, ref: dict) -> tuple[dict, dict]:
    """Read and mask one date. Returns (scene, quality_row)."""
    date = cfg.dates[key]
    bands, masks, available, missing = {}, [], [], []
    for band in REQUIRED + OPTIONAL:
        path = locate(cfg.raw_dir, date, band, cfg.inventory)
        if path is None:
            missing.append(band)
            continue
        arr, valid = read_aligned(path, ref, categorical=(band == "SCL"))
        bands[band] = arr if band == "SCL" else reflectance(arr)
        masks.append(valid)
        available.append(band)
    absent = [b for b in REQUIRED if b not in bands]
    if absent:
        raise FileNotFoundError(f"{key}: missing required bands {absent}")
    valid = np.logical_and.reduce(masks)
    scl_used = "SCL" in bands
    if scl_used:
        valid &= np.isin(bands["SCL"].astype(np.uint8), cfg.clear_scl)
    quality = {
        "year": key, "date": date, "available_bands": ",".join(available),
        "missing_bands": ",".join(missing), "scl_cloud_mask_applied": scl_used,
        "valid_pixels": int(valid.sum()), "total_pixels": int(valid.size),
        "valid_coverage_percent": round(float(valid.mean() * 100), 3),
    }
    return {"bands": bands, "valid": valid, "date": date}, quality


def build_features(scenes: dict, common: np.ndarray, keys: tuple[str, str]):
    """Feature matrix on the common footprint.

    Returns (X, finite_rows, names, index_rows, common_indices) where X already
    has non-finite rows removed and ``finite_rows`` maps X back to ``common``.
    """
    k0, k1 = keys
    arrays, names = [], []
    shared = [b for b in REQUIRED + ("B08", "B11")
              if b in scenes[k0]["bands"] and b in scenes[k1]["bands"]]
    for key in keys:
        for band in shared:
            arrays.append(scenes[key]["bands"][band][common])
            names.append(f"{key}_{band}")
    for band in shared:
        delta = scenes[k1]["bands"][band] - scenes[k0]["bands"][band]
        arrays.append(delta[common])
        names.append(f"delta_{band}")

    for key in keys:
        scenes[key]["indices"] = compute_indices(scenes[key]["bands"])
    common_indices = sorted(set(scenes[k0]["indices"]) & set(scenes[k1]["indices"]))
    index_rows = []
    for name in common_indices:
        a, b = scenes[k0]["indices"][name], scenes[k1]["indices"][name]
        d = b - a
        finite = common & np.isfinite(d)
        if finite.any():
            arrays.append(d[common])
            names.append(f"delta_{name}")
            index_rows.append({
                "index": name, "mean_2024": float(np.nanmean(a[finite])),
                "mean_2025": float(np.nanmean(b[finite])),
                "mean_change": float(np.nanmean(d[finite])),
                "valid_pixels": int(finite.sum()),
            })
    X = np.column_stack(arrays)
    finite_rows = np.isfinite(X).all(axis=1)
    return X[finite_rows], finite_rows, names, index_rows, common_indices


def cluster_features(X: np.ndarray, k: int, random_state: int = 42, n_init: int = 20) -> np.ndarray:
    """Standardise and run K-Means. Returns 1-based labels."""
    Xs = StandardScaler().fit_transform(X)
    k = min(k, len(X))
    return KMeans(n_clusters=k, random_state=random_state, n_init=n_init).fit_predict(Xs) + 1


def run(cfg: Config) -> dict:
    cfg.out_dir = Path(cfg.out_dir)
    cfg.out_dir.mkdir(parents=True, exist_ok=True)
    k0, k1 = cfg.keys

    ref_path = locate(cfg.raw_dir, cfg.dates[k0], "B02", cfg.inventory)
    if ref_path is None:
        raise FileNotFoundError(f"Missing reference raster: *{cfg.dates[k0]}*B02.tif")
    with rasterio.open(ref_path) as ds:
        profile, shape, transform, crs = ds.profile.copy(), (ds.height, ds.width), ds.transform, ds.crs
    ref = {"height": shape[0], "width": shape[1], "transform": transform, "crs": crs}

    scenes, quality = {}, []
    for key in cfg.keys:
        scenes[key], q = load_scene(cfg, key, ref)
        quality.append(q)

    common = scenes[k0]["valid"] & scenes[k1]["valid"]
    n = int(common.sum())
    if n < MIN_PIXELS:
        raise RuntimeError(f"Only {n} common valid pixels; at least {MIN_PIXELS} are required.")

    X, finite_rows, names, idx_rows, common_indices = build_features(scenes, common, cfg.keys)
    if len(X) < MIN_PIXELS:
        raise RuntimeError("Insufficient finite feature rows after index calculation.")
    labels = cluster_features(X, cfg.n_clusters, cfg.random_state, cfg.n_init)
    k = int(labels.max())

    usable = np.flatnonzero(common)[finite_rows]
    cluster_map = np.zeros(shape, dtype=np.uint8)
    cluster_map.ravel()[usable] = labels.astype(np.uint8)

    out = cfg.out_dir
    out_profile = profile.copy()
    out_profile.update(count=1, dtype="uint8", nodata=0, compress="lzw")
    with rasterio.open(out / "common_mask.tif", "w", **out_profile) as dst:
        dst.write(common.astype(np.uint8), 1)
    with rasterio.open(out / "change_clusters.tif", "w", **out_profile) as dst:
        dst.write(cluster_map, 1)

    pixel_area = abs(transform.a * transform.e - transform.b * transform.d)
    cluster_stats, geo_stats = [], []
    for c in range(1, k + 1):
        sel = labels == c
        row = {"cluster": c, "pixels": int(sel.sum()), "percentage": round(float(sel.mean() * 100), 2)}
        for j, name in enumerate(names):
            if name.startswith("delta_"):
                row[f"{name}_mean_change"] = round(float(np.mean(X[sel, j])), 6)
        cluster_stats.append(row)
        m = cluster_map == c
        cc, count = ndimage.label(m, structure=np.ones((3, 3), dtype=int))
        sizes = np.bincount(cc.ravel())[1:]
        geo_stats.append({
            "cluster": c, "pixels": int(m.sum()),
            "area_hectares": round(float(m.sum() * pixel_area / 10000), 4),
            "connected_components": int(count),
            "largest_component_pixels": int(sizes.max()) if len(sizes) else 0,
        })
    pd.DataFrame(cluster_stats).to_csv(out / "cluster_statistics.csv", index=False)
    pd.DataFrame(geo_stats).to_csv(out / "geospatial_analysis.csv", index=False)
    pd.DataFrame(quality).to_csv(out / "data_quality.csv", index=False)
    pd.DataFrame(idx_rows, columns=["index", "mean_2024", "mean_2025", "mean_change", "valid_pixels"]
                 ).to_csv(out / "index_change.csv", index=False)

    _figures(out, cluster_map, k, scenes, common, cfg.keys)

    inv = []
    if cfg.inventory is not None and Path(cfg.inventory).exists():
        inv = pd.read_csv(cfg.inventory).to_dict(orient="records")
    meta = {
        "project": "MUDVOL-AI", "version": __version__, "study_area": cfg.study_area,
        "dates": {key: _iso(d) for key, d in cfg.dates.items()},
        "nominal_target_dates": cfg.nominal_dates,
        "scene_inventory": inv, "crs": str(crs), "shape": list(shape),
        "pixel_area_square_metres": pixel_area,
        "common_valid_pixels": n, "clustered_pixels": int(len(X)),
        "feature_names": names, "available_indices": common_indices,
        "kmeans": {"n_clusters": k, "random_state": cfg.random_state, "n_init": cfg.n_init},
        "scl_masking": {q["year"]: q["scl_cloud_mask_applied"] for q in quality},
        "interpretation": INTERPRETATION,
    }
    (out / "analysis_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def _figures(out: Path, cluster_map, k, scenes, common, keys):
    fig, ax = plt.subplots(figsize=(10, 8))
    im = ax.imshow(np.where(cluster_map > 0, cluster_map, np.nan), cmap="viridis", vmin=1, vmax=k)
    ax.set_title("MUDVOL-AI | Exploratory Spectral Clusters")
    ax.set_axis_off()
    fig.colorbar(im, ax=ax, label="Spectral cluster")
    fig.tight_layout()
    fig.savefig(out / "final_change_map.png", dpi=200)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    for ax, band in zip(axes, REQUIRED):
        d = scenes[keys[1]]["bands"][band] - scenes[keys[0]]["bands"][band]
        im = ax.imshow(np.where(common, d, np.nan), cmap="RdBu_r")
        ax.set_title(f"{band} reflectance change")
        ax.set_axis_off()
        fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(out / "spectral_change.png", dpi=180)
    plt.close(fig)

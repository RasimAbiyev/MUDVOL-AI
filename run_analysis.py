"""MUDVOL-AI v2.1 unified analysis pipeline.

Reads date-stamped Sentinel-2 GeoTIFF bands from data/raw, applies available
raster validity masks and optional SCL cloud/shadow masking, computes spectral
indices when their required bands exist, performs exploratory K-Means
clustering, and exports reproducible maps/tables/metadata.

Clusters are spectral groups, not validated mudflow labels.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling
from scipy import ndimage
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
DATES = {"2024": "20240802", "2025": "20250827"}
REQUIRED = ("B02", "B03", "B04")
OPTIONAL = ("B08", "B11", "SCL")
CLEAR_SCL = (4, 5, 6)  # vegetation, bare soil, water; excludes cloud/shadow classes


def locate(date: str, band: str) -> Path | None:
    # If the acquisition downloader has selected a scene, keep every band
    # tied to that same STAC item; never silently mix scenes from one date.
    inventory = ROOT / "results" / "scene_inventory_v2.csv"
    if inventory.exists():
        try:
            selected = pd.read_csv(inventory)
            date_iso = f"{date[:4]}-{date[4:6]}-{date[6:]}"
            rows = selected[selected["date"].astype(str) == date_iso]
            if not rows.empty:
                item_id = str(rows.iloc[0]["item_id"])
                exact = RAW / f"{item_id}_{band}.tif"
                return exact if exact.exists() else None
        except Exception:
            pass
    found = sorted(RAW.glob(f"*{date}*{band}.tif"))
    return found[0] if found else None


def read_aligned(path: Path, reference: dict, categorical: bool = False):
    with rasterio.open(path) as src:
        arr = np.zeros((reference["height"], reference["width"]), dtype=np.float32)
        reproject(
            source=rasterio.band(src, 1),
            destination=arr,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=src.nodata,
            dst_transform=reference["transform"],
            dst_crs=reference["crs"],
            dst_nodata=0,
            resampling=Resampling.nearest if categorical else Resampling.bilinear,
        )
        mask = np.zeros(arr.shape, dtype=np.uint8)
        reproject(
            source=src.read_masks(1),
            destination=mask,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=reference["transform"],
            dst_crs=reference["crs"],
            resampling=Resampling.nearest,
        )
    valid = (mask > 0) & np.isfinite(arr) & (arr > 0)
    return arr, valid


def reflectance(arr: np.ndarray) -> np.ndarray:
    # Sentinel-2 L2A integer DN commonly uses a 10000 scale factor.
    positive = arr[np.isfinite(arr) & (arr > 0)]
    if positive.size == 0:
        return arr.astype(np.float32)
    return arr / 10000.0 if np.percentile(positive, 99) > 2 else arr


def safe_ratio(a, b):
    den = a + b
    return np.divide(a - b, den, out=np.full_like(a, np.nan), where=np.abs(den) > 1e-8)


def main():
    ref_path = locate(DATES["2024"], "B02")
    if ref_path is None:
        raise FileNotFoundError(f"Missing reference raster: *{DATES['2024']}*B02.tif")
    with rasterio.open(ref_path) as ds:
        profile = ds.profile.copy()
        shape = (ds.height, ds.width)
        transform = ds.transform
        crs = ds.crs
    ref = {"height": shape[0], "width": shape[1], "transform": transform, "crs": crs}

    scenes = {}
    quality = []
    for year, date in DATES.items():
        bands, masks, available = {}, [], []
        missing = []
        for band in REQUIRED + OPTIONAL:
            path = locate(date, band)
            if path is None:
                missing.append(band)
                continue
            arr, valid = read_aligned(path, ref, categorical=(band == "SCL"))
            bands[band] = arr if band == "SCL" else reflectance(arr)
            masks.append(valid)
            available.append(band)
        absent_required = [b for b in REQUIRED if b not in bands]
        if absent_required:
            raise FileNotFoundError(f"{year}: missing required bands {absent_required}")
        valid = np.logical_and.reduce(masks)
        scl_used = "SCL" in bands
        if scl_used:
            # SCL values 4, 5, 6 are clear land/water classes.
            valid &= np.isin(bands["SCL"].astype(np.uint8), CLEAR_SCL)
        scenes[year] = {"bands": bands, "valid": valid, "date": date}
        quality.append({
            "year": year, "date": date, "available_bands": ",".join(available),
            "missing_bands": ",".join(missing), "scl_cloud_mask_applied": scl_used,
            "valid_pixels": int(valid.sum()), "total_pixels": int(valid.size),
            "valid_coverage_percent": round(float(valid.mean() * 100), 3),
        })

    common = scenes["2024"]["valid"] & scenes["2025"]["valid"]
    n = int(common.sum())
    if n < 10:
        raise RuntimeError(f"Only {n} common valid pixels; at least 10 are required for exploratory clustering.")

    feature_arrays, feature_names, index_rows = [], [], []
    shared = [b for b in REQUIRED + ("B08", "B11") if b in scenes["2024"]["bands"] and b in scenes["2025"]["bands"]]
    for year in ("2024", "2025"):
        for band in shared:
            feature_arrays.append(scenes[year]["bands"][band][common])
            feature_names.append(f"{year}_{band}")

    for band in shared:
        delta = scenes["2025"]["bands"][band] - scenes["2024"]["bands"][band]
        feature_arrays.append(delta[common])
        feature_names.append(f"delta_{band}")

    index_names = []
    for year in ("2024", "2025"):
        b = scenes[year]["bands"]
        indices = {}
        if "B08" in b:
            indices["NDVI"] = safe_ratio(b["B08"], b["B04"])
            indices["NDWI"] = safe_ratio(b["B03"], b["B08"])
        if "B08" in b and "B11" in b:
            indices["NDMI"] = safe_ratio(b["B08"], b["B11"])
            indices["BSI"] = np.divide(
                (b["B11"] + b["B04"]) - (b["B08"] + b["B02"]),
                (b["B11"] + b["B04"]) + (b["B08"] + b["B02"]),
                out=np.full(shape, np.nan, dtype=np.float32),
                where=np.abs((b["B11"] + b["B04"]) + (b["B08"] + b["B02"])) > 1e-8,
            )
        scenes[year]["indices"] = indices
        index_names.extend(indices.keys())

    # Add only index deltas available at both dates.
    common_indices = sorted(set(scenes["2024"]["indices"]) & set(scenes["2025"]["indices"]))
    idx_rows = []
    for name in common_indices:
        a = scenes["2024"]["indices"][name]
        b = scenes["2025"]["indices"][name]
        d = b - a
        finite = common & np.isfinite(d)
        if finite.any():
            feature_arrays.append(d[common])
            feature_names.append(f"delta_{name}")
            idx_rows.append({
                "index": name, "mean_2024": float(np.nanmean(a[finite])),
                "mean_2025": float(np.nanmean(b[finite])),
                "mean_change": float(np.nanmean(d[finite])),
                "valid_pixels": int(finite.sum()),
            })

    # Features are aligned on the common clear-data footprint.
    X = np.column_stack(feature_arrays)
    finite_rows = np.isfinite(X).all(axis=1)
    X = X[finite_rows]
    if len(X) < 10:
        raise RuntimeError("Insufficient finite feature rows after index calculation.")
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)
    k = min(3, len(X))
    labels = KMeans(n_clusters=k, random_state=42, n_init=20).fit_predict(Xs) + 1
    valid_positions = np.flatnonzero(common)
    usable_positions = valid_positions[finite_rows]
    cluster_map = np.zeros(shape, dtype=np.uint8)
    cluster_map.ravel()[usable_positions] = labels.astype(np.uint8)

    # Raster exports.
    out_profile = profile.copy()
    out_profile.update(count=1, dtype="uint8", nodata=0, compress="lzw")
    with rasterio.open(OUT / "common_mask.tif", "w", **out_profile) as dst:
        dst.write(common.astype(np.uint8), 1)
    with rasterio.open(OUT / "change_clusters.tif", "w", **out_profile) as dst:
        dst.write(cluster_map, 1)

    # Cluster summaries and connected components.
    cluster_stats, geo_stats = [], []
    pixel_area = abs(transform.a * transform.e - transform.b * transform.d)
    for c in range(1, k + 1):
        selected = labels == c
        row = {"cluster": c, "pixels": int(selected.sum()), "percentage": round(float(selected.mean() * 100), 2)}
        for j, name in enumerate(feature_names):
            if name.startswith("delta_"):
                row[f"{name}_mean_change"] = round(float(np.mean(X[selected, j])), 6)
        cluster_stats.append(row)
        mask = cluster_map == c
        cc, count = ndimage.label(mask, structure=np.ones((3, 3), dtype=int))
        sizes = np.bincount(cc.ravel())[1:]
        geo_stats.append({
            "cluster": c, "pixels": int(mask.sum()),
            "area_hectares": round(float(mask.sum() * pixel_area / 10000), 4),
            "connected_components": int(count),
            "largest_component_pixels": int(sizes.max()) if len(sizes) else 0,
        })
    pd.DataFrame(cluster_stats).to_csv(OUT / "cluster_statistics.csv", index=False)
    pd.DataFrame(geo_stats).to_csv(OUT / "geospatial_analysis.csv", index=False)
    pd.DataFrame(quality).to_csv(OUT / "data_quality.csv", index=False)
    pd.DataFrame(idx_rows, columns=["index", "mean_2024", "mean_2025", "mean_change", "valid_pixels"]).to_csv(OUT / "index_change.csv", index=False)

    # Cluster map and true-colour previews with a shared percentile stretch.
    fig, ax = plt.subplots(figsize=(10, 8))
    image = ax.imshow(np.where(cluster_map > 0, cluster_map, np.nan), cmap="viridis", vmin=1, vmax=k)
    ax.set_title("MUDVOL-AI v2.1 | Exploratory Spectral Clusters")
    ax.set_axis_off()
    fig.colorbar(image, ax=ax, label="Spectral cluster")
    fig.tight_layout()
    fig.savefig(OUT / "final_change_map.png", dpi=200)
    plt.close(fig)

    # Visible-band mean change map.
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    for ax, band in zip(axes, REQUIRED):
        d = scenes["2025"]["bands"][band] - scenes["2024"]["bands"][band]
        shown = np.where(common, d, np.nan)
        im = ax.imshow(shown, cmap="RdBu_r")
        ax.set_title(f"{band} reflectance change")
        ax.set_axis_off()
        fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(OUT / "spectral_change.png", dpi=180)
    plt.close(fig)

    meta = {
        "project": "MUDVOL-AI", "version": "2.1",
        "study_area": "Goturdag, Azerbaijan",
        "dates": {"2024": "2024-08-02", "2025": "2025-08-27"},
        "nominal_target_dates": {"2024": "2024-08-05", "2025": "2025-08-30"},
        "date_offsets_days": {"2024": -3, "2025": -3},
        "scene_inventory": pd.read_csv(ROOT / "results" / "scene_inventory_v2.csv").to_dict(orient="records") if (ROOT / "results" / "scene_inventory_v2.csv").exists() else [],
        "crs": str(crs), "shape": list(shape), "pixel_area_square_metres": pixel_area,
        "common_valid_pixels": n, "clustered_pixels": int(len(X)),
        "feature_names": feature_names, "available_indices": common_indices,
        "scl_masking": {q["year"]: q["scl_cloud_mask_applied"] for q in quality},
        "interpretation": "Unsupervised spectral groups only; not validated mudflow detection or displacement measurement.",
    }
    (OUT / "analysis_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    print("\nPIPELINE COMPLETE. Outputs:", OUT)


if __name__ == "__main__":
    main()

"""Multi-site Sentinel-2 time-series analysis for MUDVOL-AI.

Consumes results/multisite_analysis_manifest.csv and data/site_inventory.csv.
Uses per-scene Processing Baseline to apply the correct BOA offset:
PB < 04.00: DN / 10000; PB >= 04.00: (DN - 1000) / 10000.
The 2.5 km buffers are provisional screening AOIs, not geological boundaries.
SCL 4/5/6 is the broad clear mask; a separate land-only (4/5) summary is
reported to expose the effect of including water class 6.

This is exploratory spectral-change analysis, not mudflow detection,
deformation measurement, eruption prediction, or hazard assessment.
"""
from __future__ import annotations

import json
import re
import warnings
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import planetary_computer
import rasterio
from pystac_client import Client
from rasterio.enums import Resampling
from rasterio.mask import mask
from rasterio.vrt import WarpedVRT
from shapely.geometry import Point, mapping
from shapely.ops import transform as geom_transform
from pyproj import Transformer

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "results" / "multisite_analysis_manifest.csv"
INVENTORY = ROOT / "data" / "site_inventory.csv"
OUT = ROOT / "outputs_multisite"
COLLECTION = "sentinel-2-l2a"
BANDS = ("B02", "B03", "B04", "B08", "B11", "SCL")
CLEAR_CLASSES = (4, 5, 6)
LAND_CLASSES = (4, 5)
TARGET_CRS = "EPSG:32639"
TO_UTM = Transformer.from_crs("EPSG:4326", TARGET_CRS, always_xy=True).transform
RATIO_EPS = 1e-8


def reflectance(dn: np.ndarray, baseline: str) -> np.ndarray:
    """Convert L2A DN to BOA reflectance using the scene's processing baseline."""
    version = float(str(baseline).strip())
    values = dn.astype(np.float32)
    offset = 1000.0 if version >= 4.0 else 0.0
    result = (values - offset) / 10000.0
    result[dn <= 0] = np.nan
    return result


def ratio(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    den = a + b
    return np.divide(a - b, den, out=np.full(a.shape, np.nan, np.float32),
                     where=np.isfinite(den) & (np.abs(den) > RATIO_EPS))


def safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value))


def masked_read(asset_href: str, reference, geometry, categorical=False):
    """Read an asset on the B02 grid and crop it to one site buffer."""
    method = Resampling.nearest if categorical else Resampling.bilinear
    with WarpedVRT(
        rasterio.open(asset_href),
        crs=reference.crs,
        transform=reference.transform,
        width=reference.width,
        height=reference.height,
        resampling=method,
        nodata=0,
    ) as vrt:
        arr, transform = mask(vrt, [mapping(geometry)], crop=True,
                              filled=False, nodata=0)
        data = np.asarray(arr[0].filled(0))
        valid = (~np.ma.getmaskarray(arr[0])) & (data > 0)
        return data, valid, transform, vrt.profile.copy()


def main():
    if not MANIFEST.exists() or not INVENTORY.exists():
        raise FileNotFoundError(
            "Required files missing. Run build_analysis_manifest.py and ensure "
            "data/site_inventory.csv is present."
        )
    manifest = pd.read_csv(MANIFEST)
    sites = pd.read_csv(INVENTORY)
    required_cols = {"item_id", "date"}
    if not required_cols.issubset(manifest.columns):
        raise ValueError(f"Manifest must contain columns: {sorted(required_cols)}")
    if not {"site", "longitude", "latitude", "aoi_radius_m"}.issubset(sites.columns):
        raise ValueError("site_inventory.csv is missing required site/AOI columns.")

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "indices").mkdir(exist_ok=True)
    catalog = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
    time_rows, quality_rows, scene_rows = [], [], []

    for scene_no, row in manifest.reset_index(drop=True).iterrows():
        item_id = str(row["item_id"])
        date = str(row["date"])[:10]
        matches = list(catalog.search(
            collections=[COLLECTION], ids=[item_id], max_items=1
        ).items())
        if not matches:
            raise RuntimeError(f"STAC item not found: {item_id}")
        item = planetary_computer.sign(matches[0])
        baseline = item.properties.get("s2:processing_baseline")
        if baseline is None:
            raise ValueError(f"Missing s2:processing_baseline for {item_id}")
        version = float(str(baseline))
        missing = [band for band in BANDS if band not in item.assets]
        if missing:
            raise RuntimeError(f"{item_id}: missing assets {missing}")

        print(f"[{scene_no + 1}/{len(manifest)}] {date} PB {baseline} {item.id}", flush=True)
        scene_rows.append({
            "date": date, "item_id": item.id,
            "platform": item.properties.get("platform"),
            "processing_baseline": baseline,
            "reflectance_formula": "(DN-1000)/10000" if version >= 4 else "DN/10000",
            "scene_cloud_percent": item.properties.get("eo:cloud_cover"),
        })

        for site_row in sites.itertuples(index=False):
            site = str(site_row.site)
            radius = float(site_row.aoi_radius_m)
            point = geom_transform(TO_UTM, Point(
                float(site_row.longitude), float(site_row.latitude)
            ))
            aoi = point.buffer(radius, resolution=48)
            hrefs = {band: item.assets[band].href for band in BANDS}

            with rasterio.open(hrefs["B02"]) as reference:
                arrays, masks = {}, []
                out_transform = None
                out_profile = None
                for band in BANDS:
                    arr, valid, transform, profile = masked_read(
                        hrefs[band], reference, aoi, categorical=(band == "SCL")
                    )
                    if out_transform is None:
                        out_transform, out_profile = transform, profile
                    arrays[band] = arr if band == "SCL" else reflectance(arr, baseline)
                    masks.append(valid)
            shape_set = {a.shape for a in arrays.values()}
            if len(shape_set) != 1:
                raise RuntimeError(f"Aligned arrays have different shapes: {item.id} {site} {shape_set}")

            scl = arrays["SCL"].astype(np.uint8)
            source_valid = np.logical_and.reduce(masks)
            clear = source_valid & np.isin(scl, CLEAR_CLASSES)
            land = source_valid & np.isin(scl, LAND_CLASSES)
            b = arrays
            indices = {
                "NDVI": ratio(b["B08"], b["B04"]),
                "NDWI": ratio(b["B03"], b["B08"]),
                "NDMI": ratio(b["B08"], b["B11"]),
            }
            numerator = (b["B11"] + b["B04"]) - (b["B08"] + b["B02"])
            denominator = (b["B11"] + b["B04"]) + (b["B08"] + b["B02"])
            indices["BSI"] = np.divide(
                numerator, denominator,
                out=np.full(numerator.shape, np.nan, np.float32),
                where=np.isfinite(denominator) & (np.abs(denominator) > RATIO_EPS),
            )

            index_valid = clear.copy()
            for value in indices.values():
                index_valid &= np.isfinite(value)
            land_valid = land.copy()
            for value in indices.values():
                land_valid &= np.isfinite(value)

            for name, values in indices.items():
                values[~clear] = np.nan
            stack = np.stack([indices[k] for k in ("NDVI", "NDWI", "NDMI", "BSI")])
            site_dir = OUT / "indices" / safe_name(site)
            site_dir.mkdir(parents=True, exist_ok=True)
            tif_path = site_dir / f"{date}_{safe_name(item.id)}_indices.tif"
            profile = out_profile.copy()
            profile.update(
                driver="GTiff", height=stack.shape[1], width=stack.shape[2],
                count=4, dtype="float32", crs=TARGET_CRS,
                transform=out_transform, nodata=np.nan,
                compress="deflate", predictor=3,
            )
            with rasterio.open(tif_path, "w", **profile) as dst:
                dst.write(stack.astype(np.float32))
                for band_no, name in enumerate(("NDVI", "NDWI", "NDMI", "BSI"), 1):
                    dst.set_band_description(band_no, name)
                dst.update_tags(
                    acquisition_date=date, item_id=item.id,
                    processing_baseline=str(baseline),
                    reflectance_formula=scene_rows[-1]["reflectance_formula"],
                    site=site, aoi=f"provisional_{radius:g}m_buffer",
                    interpretation="Exploratory spectral indices; not validated mudflow labels",
                )

            total = int(clear.size)
            quality_rows.append({
                "site": site, "date": date, "item_id": item.id,
                "processing_baseline": baseline,
                "scene_cloud_percent": item.properties.get("eo:cloud_cover"),
                "total_aoi_pixels": total,
                "source_valid_pixels": int(source_valid.sum()),
                "clear_scl_4_5_6_pixels": int(clear.sum()),
                "land_scl_4_5_pixels": int(land.sum()),
                "clear_coverage_percent": round(100 * float(clear.mean()), 3),
                "land_coverage_percent": round(100 * float(land.mean()), 3),
                "scl_water_pixels": int((source_valid & (scl == 6)).sum()),
                "output_geotiff": str(tif_path.relative_to(ROOT)),
            })
            for mask_name, valid_mask in (("clear_4_5_6", index_valid), ("land_4_5", land_valid)):
                record = {
                    "site": site, "date": date, "item_id": item.id,
                    "processing_baseline": baseline,
                    "mask": mask_name, "valid_pixels": int(valid_mask.sum()),
                }
                for name, values in indices.items():
                    vals = values[valid_mask]
                    record[f"{name.lower()}_mean"] = float(np.mean(vals)) if vals.size else np.nan
                    record[f"{name.lower()}_median"] = float(np.median(vals)) if vals.size else np.nan
                    record[f"{name.lower()}_std"] = float(np.std(vals)) if vals.size else np.nan
                time_rows.append(record)

    timeseries = pd.DataFrame(time_rows).sort_values(["site", "mask", "date"])
    quality = pd.DataFrame(quality_rows).sort_values(["site", "date"])
    scenes = pd.DataFrame(scene_rows).drop_duplicates("item_id")
    timeseries.to_csv(OUT / "site_timeseries.csv", index=False)
    quality.to_csv(OUT / "scene_quality_by_site.csv", index=False)
    scenes.to_csv(OUT / "scene_radiometry_metadata.csv", index=False)

    # Per-site time-series figures; separate masks are shown as distinct files.
    for site in timeseries["site"].unique():
        for mask_name in ("clear_4_5_6", "land_4_5"):
            subset = timeseries[
                (timeseries["site"] == site) & (timeseries["mask"] == mask_name)
            ].sort_values("date")
            if subset.empty:
                continue
            fig, axes = plt.subplots(2, 2, figsize=(12, 7), sharex=True)
            for ax, index_name in zip(axes.flat, ("ndvi", "ndwi", "ndmi", "bsi")):
                ax.plot(pd.to_datetime(subset["date"]), subset[f"{index_name}_mean"], marker="o")
                ax.set_title(f"{index_name.upper()} mean")
                ax.set_ylabel("Index")
                ax.grid(True, alpha=0.25)
            fig.suptitle(f"{site} — Sentinel-2 spectral-index time series ({mask_name})")
            fig.tight_layout()
            fig.savefig(OUT / f"{safe_name(site)}_{mask_name}_timeseries.png", dpi=180)
            plt.close(fig)

    metadata = {
        "project": "MUDVOL-AI",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "scene_count": int(scenes.shape[0]),
        "site_count": int(sites.shape[0]),
        "site_names": sites["site"].astype(str).tolist(),
        "processing_baseline_rule": {
            "below_04_00": "DN/10000",
            "04_00_or_higher": "(DN-1000)/10000",
        },
        "clear_scl_classes": list(CLEAR_CLASSES),
        "land_only_scl_classes": list(LAND_CLASSES),
        "aoi_note": "2.5 km provisional screening buffers, not geological boundaries",
        "interpretation_limit": "Spectral indices do not independently validate mudflow movement, deformation, eruption, or hazard.",
        "outputs": [
            "site_timeseries.csv", "scene_quality_by_site.csv",
            "scene_radiometry_metadata.csv", "indices/<site>/*.tif",
            "*_timeseries.png",
        ],
    }
    (OUT / "run_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    print("\nMULTI-SITE ANALYSIS COMPLETE")
    print(f"Scenes: {len(scenes)} | Sites: {len(sites)} | Time-series rows: {len(timeseries)}")
    print(f"Outputs: {OUT}")
    print("\nPer-site scene counts:")
    print(quality.groupby("site").size().to_string())
    print("\nQuality coverage summary (%):")
    print(quality.groupby("site")["clear_coverage_percent"].agg(["min", "median", "max"]).round(2).to_string())


if __name__ == "__main__":
    with warnings.catch_warnings():
        warnings.simplefilter("once")
        main()

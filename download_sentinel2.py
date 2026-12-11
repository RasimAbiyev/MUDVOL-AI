"""Download AOI-clipped Sentinel-2 L2A scenes for MUDVOL-AI.

The acquisitions are deliberately pinned to the verified full-AOI scenes:
2024-08-02 (S2B) and 2025-08-27 (S2B). They are near-date substitutes for
the original target dates, not the original dates themselves.
"""
from pathlib import Path

import planetary_computer as pc
import pandas as pd
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from pystac_client import Client
from pyproj import Transformer
from shapely.geometry import box, shape
from shapely.ops import transform as geom_transform

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
BBOX = [49.3346, 39.9543, 49.3846, 40.0043]
TARGETS = {
    "2024-08-02": "S2B_MSIL2A_20240802T072619_R049_T39TUE_20240802T085501",
    "2025-08-27": "S2B_MSIL2A_20250827T072619_R049_T39TUE_20250827T082849",
}
BANDS = ("B02", "B03", "B04", "B08", "B11", "SCL")
PROJECT = Transformer.from_crs("EPSG:4326", "EPSG:32639", always_xy=True).transform
AOI_UTM = geom_transform(PROJECT, box(*BBOX))


def find_pinned_scene(catalog, date, expected_id):
    items = list(catalog.search(collections=["sentinel-2-l2a"], ids=[expected_id], max_items=1).items())
    item = items[0] if items else None
    if item is None:
        raise RuntimeError(f"Pinned STAC item not found: {expected_id}")
    if item.datetime.strftime("%Y-%m-%d") != date:
        raise RuntimeError(f"Unexpected acquisition date for {expected_id}")
    footprint = geom_transform(PROJECT, shape(item.geometry))
    coverage = footprint.intersection(AOI_UTM).area / AOI_UTM.area * 100
    print(f"{date}: {expected_id} | AOI footprint coverage={coverage:.2f}%")
    if coverage < 99.5:
        raise RuntimeError(
            f"Scene covers only {coverage:.2f}% of AOI; refusing incomplete download."
        )
    return item, coverage


def download_band(item, band):
    signed = pc.sign(item)
    if band not in signed.assets:
        raise RuntimeError(f"Required Sentinel-2 asset missing: {band}")
    with rasterio.open(signed.assets[band].href) as src:
        bounds = transform_bounds("EPSG:4326", src.crs, *BBOX, densify_pts=21)
        window = from_bounds(*bounds, transform=src.transform)
        window = window.round_offsets().round_lengths()
        data = src.read(1, window=window, boundless=True, fill_value=0)
        profile = src.profile.copy()
        profile.update(
            height=data.shape[0],
            width=data.shape[1],
            transform=src.window_transform(window),
            compress="deflate",
        )
    output = RAW / f"{item.id}_{band}.tif"
    with rasterio.open(output, "w", **profile) as dst:
        dst.write(data, 1)
    return output


def main():
    catalog = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
    rows = []
    for date, expected_id in TARGETS.items():
        item, coverage = find_pinned_scene(catalog, date, expected_id)
        cloud = item.properties.get("eo:cloud_cover")
        print(f"Downloading {date}; cloud cover={cloud}%")
        row = {
            "date": date, "item_id": item.id,
            "cloud_cover_percent": cloud,
            "aoi_footprint_coverage_percent": round(coverage, 3),
        }
        for band in BANDS:
            path = download_band(item, band)
            row[band] = str(path.relative_to(ROOT))
            print(f"  {band}: {path.name}")
        rows.append(row)

    inventory_path = ROOT / "results" / "scene_inventory_v2.csv"
    inventory_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(inventory_path, index=False)
    print(f"\nDownload complete: {inventory_path}")
    print("Next: python run_analysis.py")


if __name__ == "__main__":
    main()

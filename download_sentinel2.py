"""Download matching Sentinel-2 L2A bands for the two MUDVOL-AI target dates.

Uses Microsoft Planetary Computer STAC. BBOX is an approximate AOI inherited
from the initial prototype and MUST be visually/geographically verified.
"""
from datetime import datetime, timezone
from pathlib import Path

import planetary_computer as pc
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from pystac_client import Client

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

# Approximate Goturdag AOI used by the initial prototype. Verify before research use.
LON, LAT, HALF = 49.36, 39.97, 0.025
BBOX = [LON - HALF, LAT - HALF, LON + HALF, LAT + HALF]
TARGET_DATES = ("2024-08-05", "2025-08-30")
BANDS = ("B02", "B03", "B04", "B08", "B11", "SCL")


def find_scene(catalog, date):
    start = f"{date}T00:00:00Z"
    end = f"{date}T23:59:59Z"
    search = catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=BBOX,
        datetime=f"{start}/{end}",
        query={"eo:cloud_cover": {"lt": 80}},
        max_items=100,
    )
    items = list(search.items())
    if not items:
        raise RuntimeError(f"No Sentinel-2 L2A scene found for {date} and AOI.")
    items.sort(key=lambda item: item.properties.get("eo:cloud_cover", 100))
    return items[0]


def download_band(item, band):
    signed = pc.sign(item)
    if band not in signed.assets:
        print(f"  SKIP {band}: asset unavailable")
        return None
    href = signed.assets[band].href
    with rasterio.open(href) as src:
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
    path = RAW / f"{item.id}_{band}.tif"
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(data, 1)
    return path


def main():
    catalog = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
    inventory = []
    for date in TARGET_DATES:
        print(f"Searching {date} ...")
        item = find_scene(catalog, date)
        cloud = item.properties.get("eo:cloud_cover")
        print(f"Selected {item.id} | cloud cover={cloud}%")
        row = {"date": date, "item_id": item.id, "cloud_cover_percent": cloud}
        for band in BANDS:
            path = download_band(item, band)
            row[band] = str(path.relative_to(ROOT)) if path else "unavailable"
            if path:
                print(f"  saved {band}: {path.name}")
        inventory.append(row)

    import pandas as pd
    pd.DataFrame(inventory).to_csv(ROOT / "results" / "scene_inventory_v2.csv", index=False)
    print("\nDownload finished. Run: python run_analysis.py")


if __name__ == "__main__":
    main()

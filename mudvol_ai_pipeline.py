"""
MUDVOL-AI: Sentinel-2 data acquisition and first-change-screening prototype.
This script downloads small Goturdag RGB chips from Microsoft Planetary Computer,
creates true-colour previews and a simple RGB change visualization.
It does NOT claim to detect geological mudflow or measure ground displacement.
"""
from pathlib import Path
from datetime import datetime, timezone
import csv
import json
import warnings

import numpy as np
import requests
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from PIL import Image
from pystac_client import Client
import planetary_computer as pc

ROOT = Path(r"C:\MUDVOL-AI")
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
for p in (RAW, PROC, RESULTS):
    p.mkdir(parents=True, exist_ok=True)

# Approximate initial study-area centre; adjust after checking the published site map.
LON, LAT = 49.36, 39.97
HALF = 0.025
BBOX = [LON - HALF, LAT - HALF, LON + HALF, LAT + HALF]
START_DATE = "2023-01-01"
END_DATE = datetime.now(timezone.utc).date().isoformat()
MAX_CLOUD = 25
MIN_GAP_DAYS = 180

def get_chip(item, band):
    signed = pc.sign(item)
    if band not in signed.assets:
        raise KeyError(f"Band {band} not present in item {item.id}")
    href = signed.assets[band].href
    with rasterio.Env():
        with rasterio.open(href) as ds:
            bounds = transform_bounds("EPSG:4326", ds.crs, *BBOX, densify_pts=21)
            win = from_bounds(*bounds, transform=ds.transform)
            win = win.round_offsets().round_lengths()
            data = ds.read(1, window=win, boundless=True, fill_value=0)
            transform = ds.window_transform(win)
            profile = ds.profile.copy()
            profile.update(
                height=data.shape[0], width=data.shape[1],
                transform=transform, compress="deflate"
            )
    out = RAW / f"{item.id}_{band}.tif"
    with rasterio.open(out, "w", **profile) as dst:
        dst.write(data, 1)
    return data, out

def stretch(arr):
    valid = arr[arr > 0]
    if valid.size == 0:
        return np.zeros(arr.shape, dtype=np.uint8)
    lo, hi = np.percentile(valid, [2, 98])
    if hi <= lo:
        hi = lo + 1
    return np.clip((arr.astype(np.float32) - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)

def main():
    print("MUDVOL-AI | Goturdag Sentinel-2 search")
    print("AOI bbox:", BBOX)
    print("Date range:", START_DATE, "to", END_DATE)

    api = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
    search = api.search(
        collections=["sentinel-2-l2a"],
        bbox=BBOX,
        datetime=f"{START_DATE}/{END_DATE}",
        query={"eo:cloud_cover": {"lt": MAX_CLOUD}},
        max_items=200
    )
    items = list(search.items())
    print("Matching scenes:", len(items))
    if not items:
        print("No scenes found. Increase MAX_CLOUD to 40 or widen the date range.")
        return

    items.sort(key=lambda x: (x.properties.get("eo:cloud_cover", 100), x.datetime), reverse=False)
    # Choose the clearest recent scene and the clearest scene at least MIN_GAP_DAYS away.
    best = items[0]
    candidates = [
        x for x in items
        if abs((best.datetime.date() - x.datetime.date()).days) >= MIN_GAP_DAYS
    ]
    if not candidates:
        # If there is no sufficiently separated pair, use oldest available distinct date.
        candidates = [x for x in items if x.datetime.date() != best.datetime.date()]
    chosen = [best]
    if candidates:
        candidates.sort(key=lambda x: (x.properties.get("eo:cloud_cover", 100), x.datetime), reverse=False)
        chosen.append(candidates[0])
    else:
        print("Only one usable acquisition date found; producing a single-scene preview.")

    rows = []
    previews = []
    for item in chosen:
        date = item.datetime.date().isoformat()
        cloud = item.properties.get("eo:cloud_cover")
        print(f"\nDownloading chip: {date} | cloud={cloud}% | {item.id}")
        bands = {}
        for band in ("B04", "B03", "B02"):
            arr, path = get_chip(item, band)
            bands[band] = arr
            print(f"  saved {band}: {path.name} | shape={arr.shape}")
        # All three visible bands are 10 m and should have matching dimensions.
        rgb = np.dstack([stretch(bands["B04"]), stretch(bands["B03"]), stretch(bands["B02"])])
        png = PROC / f"goturdag_{date}_true_color.png"
        Image.fromarray(rgb).save(png)
        previews.append((date, rgb))
        rows.append({
            "date": date, "item_id": item.id, "cloud_cover_percent": cloud,
            "bbox_wgs84": json.dumps(BBOX), "source": "Microsoft Planetary Computer / Sentinel-2 L2A",
            "preview": str(png)
        })
        print("  preview:", png)

    csv_path = RESULTS / "scene_inventory.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    if len(previews) == 2:
        # Basic visualization only; different illumination/season can create differences.
        a, b = previews[0][1], previews[1][1]
        if a.shape != b.shape:
            print("Warning: image dimensions differ; skipping pixelwise difference.")
        else:
            diff = np.mean(np.abs(a.astype(np.int16) - b.astype(np.int16)), axis=2)
            diff8 = stretch(diff.astype(np.uint16))
            diff_path = RESULTS / "goturdag_rgb_change_screening.png"
            Image.fromarray(diff8).save(diff_path)
            print("RGB change screening:", diff_path)

    report = RESULTS / "first_run.txt"
    with report.open("w", encoding="utf-8") as f:
        f.write("MUDVOL-AI first data acquisition run\n")
        f.write(f"Run date UTC: {datetime.now(timezone.utc).isoformat()}\n")
        f.write(f"AOI bbox WGS84: {BBOX}\n")
        f.write(f"Search period: {START_DATE} to {END_DATE}\n")
        f.write(f"Cloud threshold: {MAX_CLOUD}%\n")
        f.write(f"Scenes selected: {len(rows)}\n")
        f.write("Interpretation: RGB change screening is exploratory only; it is not validated mudflow segmentation or displacement measurement.\n")
    print("\nDONE")
    print("Inventory:", csv_path)
    print("Run report:", report)
    print("Next: visually inspect both true-colour PNGs and confirm that the AOI actually covers the intended Goturdag feature.")

if __name__ == "__main__":
    main()

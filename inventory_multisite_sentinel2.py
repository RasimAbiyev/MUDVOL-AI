"""Inventory Sentinel-2 L2A acquisitions for the three MUDVOL-AI pilot sites.

The 2.5 km circles are provisional screening buffers around published edifice
coordinates, NOT authoritative geological boundaries or mapped flow extents.
This script inventories STAC metadata only; it does not download imagery.
"""
from pathlib import Path

import pandas as pd
from pyproj import Transformer
from pystac_client import Client
from shapely.geometry import Point, mapping, shape
from shapely.ops import transform as geom_transform

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results" / "multisite_sentinel2_inventory.csv"
RADIUS_M = 2500
DATE_RANGE = "2017-01-01/2026-12-31"
MAX_CLOUD = 50.0

# Coordinates transcribed from Komatsu & Feyzullayev (2024), table of edifices.
# Verify names/coordinates against an authoritative national geological source
# before treating these points or buffers as final study-area boundaries.
SITES = {
    "Goturdag": (49.35905, 39.973044),
    "Lokbatan": (49.708319, 40.304322),
    "Bozdag-Gobu": (49.700803, 40.430214),
}

TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32639", always_xy=True).transform
TO_WGS84 = Transformer.from_crs("EPSG:32639", "EPSG:4326", always_xy=True).transform


def site_buffer(lon, lat):
    point_utm = geom_transform(TO_UTM, Point(lon, lat))
    circle_utm = point_utm.buffer(RADIUS_M, resolution=48)
    return circle_utm, geom_transform(TO_WGS84, circle_utm)


def main():
    catalog = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
    rows = []

    for site, (lon, lat) in SITES.items():
        aoi_utm, aoi_wgs84 = site_buffer(lon, lat)
        search = catalog.search(
            collections=["sentinel-2-l2a"],
            intersects=mapping(aoi_wgs84),
            datetime=DATE_RANGE,
            query={"eo:cloud_cover": {"lt": MAX_CLOUD}},
            max_items=10000,
        )
        items = list(search.items())
        print(f"{site}: {len(items)} candidate scenes")

        for item in items:
            footprint_utm = geom_transform(TO_UTM, shape(item.geometry))
            coverage = footprint_utm.intersection(aoi_utm).area / aoi_utm.area * 100
            props = item.properties
            rows.append({
                "site": site,
                "longitude": lon,
                "latitude": lat,
                "aoi_type": f"provisional_{RADIUS_M}m_screening_buffer",
                "aoi_radius_m": RADIUS_M,
                "date": item.datetime.date().isoformat(),
                "item_id": item.id,
                "platform": props.get("platform"),
                "mgrs_tile": props.get("s2:mgrs_tile"),
                "cloud_cover_scene_percent": props.get("eo:cloud_cover"),
                "aoi_footprint_coverage_percent": round(coverage, 3),
                "collection": "sentinel-2-l2a",
            })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(["site", "date", "cloud_cover_scene_percent"])
    df.to_csv(OUT, index=False)
    print(f"Saved {len(df)} records to {OUT}")
    if not df.empty:
        print("\nScene counts by site:")
        print(df.groupby("site").size().to_string())
        print("\nBest coverage/cloud candidates per site:")
        print(
            df.sort_values(
                ["site", "aoi_footprint_coverage_percent", "cloud_cover_scene_percent"],
                ascending=[True, False, True],
            ).groupby("site").head(5)[
                ["site", "date", "item_id", "cloud_cover_scene_percent",
                 "aoi_footprint_coverage_percent"]
            ].to_string(index=False)
        )


if __name__ == "__main__":
    main()

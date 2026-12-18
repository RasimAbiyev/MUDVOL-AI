import os
import json
import pandas as pd
import rasterio

print("\n========== MUDVOL-AI FINAL AUDIT ==========\n")

# 1. Metadata
for path in [
    "outputs/analysis_metadata.json",
    "outputs/data_quality.csv",
    "outputs/index_change.csv",
    "outputs/geospatial_analysis.csv",
    "outputs/cluster_statistics.csv"
]:
    print(f"\n--- {path} ---")
    if path.endswith(".json"):
        with open(path, encoding="utf-8") as f:
            print(json.dumps(json.load(f), indent=2))
    else:
        print(pd.read_csv(path).to_string(index=False))

# 2. Raster validation
for path in [
    "outputs/change_clusters.tif",
    "outputs/common_mask.tif"
]:
    print(f"\n--- RASTER: {path} ---")
    with rasterio.open(path) as src:
        print("Shape:", src.height, src.width)
        print("CRS:", src.crs)
        print("Resolution:", src.res)
        print("Bands:", src.count)
        print("NoData:", src.nodata)
        print("Bounds:", src.bounds)

        arr = src.read(1)
        print("Unique values:", pd.Series(arr.ravel()).value_counts().head(10).to_dict())

# 3. Python scripts
print("\n========== SCRIPT INVENTORY ==========")
for name in sorted(os.listdir(".")):
    if name.endswith(".py"):
        print(name, os.path.getsize(name), "bytes")

# 4. Output inventory
print("\n========== OUTPUT INVENTORY ==========")
for root, dirs, files in os.walk("outputs"):
    for name in files:
        path = os.path.join(root, name)
        print(path, os.path.getsize(path), "bytes")

print("\n========== AUDIT COMPLETED ==========")

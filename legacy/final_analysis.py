import rasterio
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy import ndimage
from pathlib import Path

out = Path("outputs")

with rasterio.open(out / "change_clusters.tif") as ds:
    clusters = ds.read(1)
    transform = ds.transform
    profile = ds.profile.copy()
    pixel_area = abs(transform.a * transform.e - transform.b * transform.d)

results = []

for cluster in [1, 2, 3]:
    mask = clusters == cluster
    labels, count = ndimage.label(
        mask,
        structure=np.ones((3, 3), dtype=int)
    )

    sizes = np.bincount(labels.ravel())[1:]
    area = mask.sum() * pixel_area / 10000

    results.append({
        "cluster": cluster,
        "pixels": int(mask.sum()),
        "area_hectares": round(area, 4),
        "connected_components": int(count),
        "largest_component_pixels": int(sizes.max()) if len(sizes) else 0
    })

df = pd.DataFrame(results)
df.to_csv(out / "geospatial_analysis.csv", index=False)

print("\nGEOSPATIAL ANALYSIS")
print(df.to_string(index=False))

# Create final map
fig, ax = plt.subplots(figsize=(12, 9))

im = ax.imshow(
    np.where(clusters > 0, clusters, np.nan),
    cmap="viridis",
    interpolation="nearest",
    vmin=1,
    vmax=3
)

ax.set_title("MUDVOL-AI | Geospatial Change Analysis")
ax.set_xlabel("Pixel X")
ax.set_ylabel("Pixel Y")

plt.colorbar(im, ax=ax, label="Spectral Cluster")
plt.tight_layout()
plt.savefig(out / "final_change_map.png", dpi=250)
plt.close()

print("\nFINAL MAP SAVED")
print("All outputs:", out.resolve())

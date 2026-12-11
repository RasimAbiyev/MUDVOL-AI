import rasterio
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

root = Path("data/raw")
out = Path("outputs")
out.mkdir(exist_ok=True)

dates = {
    "2024": "20240805",
    "2025": "20250830"
}

data = {}

for year, date in dates.items():
    bands = {}

    for band in ["B02", "B03", "B04"]:
        f = next(root.glob(f"*{date}*{band}.tif"))

        with rasterio.open(f) as ds:
            bands[band] = ds.read(1).astype(np.float32) / 10000
            if band == "B02":
                profile = ds.profile.copy()
                valid = ds.read_masks(1) > 0

    data[year] = {"bands": bands, "valid": valid}

common = data["2024"]["valid"] & data["2025"]["valid"]

# Feature engineering
features = []

for year in ["2024", "2025"]:
    for band in ["B02", "B03", "B04"]:
        features.append(data[year]["bands"][band][common])

for band in ["B02", "B03", "B04"]:
    features.append(
        data["2025"]["bands"][band][common] -
        data["2024"]["bands"][band][common]
    )

X = np.column_stack(features)

print("FEATURE MATRIX:", X.shape)

# Normalize
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# KMeans
model = KMeans(
    n_clusters=3,
    random_state=42,
    n_init=20
)

labels = model.fit_predict(X_scaled)

# Save cluster map
cluster_map = np.zeros(common.shape, dtype=np.uint8)
cluster_map[common] = labels + 1

profile.update(
    dtype="uint8",
    count=1,
    nodata=0,
    compress="lzw"
)

with rasterio.open(out / "change_clusters.tif", "w", **profile) as dst:
    dst.write(cluster_map, 1)

# Cluster statistics
results = []

for cluster in range(3):
    selected = labels == cluster

    row = {
        "cluster": cluster + 1,
        "pixels": int(selected.sum()),
        "percentage": round(selected.mean() * 100, 2)
    }

    for i, band in enumerate(["B02", "B03", "B04"]):
        row[f"{band}_mean_change"] = round(
            float(X[selected, 6 + i].mean()), 5
        )

    results.append(row)

df = pd.DataFrame(results)
df.to_csv(out / "cluster_statistics.csv", index=False)

print("\nCLUSTER STATISTICS")
print(df.to_string(index=False))

# Visualization
plt.figure(figsize=(11, 8))
plt.imshow(
    np.where(common, cluster_map, np.nan),
    cmap="viridis",
    vmin=1,
    vmax=3
)
plt.colorbar(label="Cluster")
plt.title("MUDVOL-AI | Unsupervised Change Detection")
plt.axis("off")
plt.savefig(out / "change_clusters.png", dpi=200, bbox_inches="tight")
plt.close()

print("\nML PROCESSING COMPLETE")
print("Saved:", out.resolve())

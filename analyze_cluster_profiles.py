import pandas as pd
import matplotlib.pyplot as plt
import os

path = "outputs/cluster_statistics.csv"

df = pd.read_csv(path)

# Spektral kanallar
bands = [
    "delta_B02_mean_change",
    "delta_B03_mean_change",
    "delta_B04_mean_change",
    "delta_B08_mean_change",
    "delta_B11_mean_change"
]

# Spektral indekslər
indices = [
    "delta_BSI_mean_change",
    "delta_NDMI_mean_change",
    "delta_NDVI_mean_change",
    "delta_NDWI_mean_change"
]

os.makedirs("outputs/figures", exist_ok=True)

# 1. Spectral band profile
plt.figure(figsize=(10, 6))

for _, row in df.iterrows():
    plt.plot(
        ["B02", "B03", "B04", "B08", "B11"],
        row[bands].values.astype(float),
        marker="o",
        label=f"Cluster {int(row['cluster'])}"
    )

plt.axhline(0, linestyle="--", linewidth=0.8)
plt.xlabel("Sentinel-2 Spectral Bands")
plt.ylabel("Mean Reflectance Change")
plt.title("Spectral Band Profiles by Cluster")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(
    "outputs/figures/spectral_profiles.png",
    dpi=300
)
plt.close()

# 2. Spectral index profile
plt.figure(figsize=(10, 6))

for _, row in df.iterrows():
    plt.plot(
        ["BSI", "NDMI", "NDVI", "NDWI"],
        row[indices].values.astype(float),
        marker="o",
        label=f"Cluster {int(row['cluster'])}"
    )

plt.axhline(0, linestyle="--", linewidth=0.8)
plt.xlabel("Spectral Indices")
plt.ylabel("Mean Index Change")
plt.title("Spectral Index Profiles by Cluster")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(
    "outputs/figures/index_profiles.png",
    dpi=300
)
plt.close()

print("VISUALIZATION COMPLETED")
print("Generated:")
print("1. spectral_profiles.png")
print("2. index_profiles.png")

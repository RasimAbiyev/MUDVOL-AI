import rasterio
import numpy as np
from pathlib import Path
from rasterio.plot import reshape_as_image
import matplotlib.pyplot as plt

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
        files = list(root.glob(f"*{date}*{band}.tif"))

        if not files:
            raise FileNotFoundError(f"Missing {year} {band}")

        with rasterio.open(files[0]) as ds:
            bands[band] = ds.read(1).astype(np.float32)
            if band == "B02":
                profile = ds.profile.copy()
                masks = {}

            masks[band] = ds.read_masks(1) > 0

    valid = np.logical_and.reduce(list(masks.values()))

    data[year] = {
        "bands": bands,
        "valid": valid
    }

    print(year, "VALID:", valid.sum())

common = data["2024"]["valid"] & data["2025"]["valid"]

print("\nCOMMON VALID PIXELS:", common.sum())

if common.sum() == 0:
    raise RuntimeError("No common valid pixels. Check source imagery.")

# Create RGB composites using common percentile stretch
rgb_images = {}

for year in dates:
    rgb = np.stack([
        data[year]["bands"]["B04"],
        data[year]["bands"]["B03"],
        data[year]["bands"]["B02"]
    ], axis=-1)

    pixels = rgb[common]

    low, high = np.percentile(pixels, [2, 98])

    rgb = np.clip((rgb - low) / (high - low + 1e-8), 0, 1)
    rgb[~common] = 0

    rgb_images[year] = rgb

    plt.figure(figsize=(10, 8))
    plt.imshow(rgb)
    plt.title(f"MUDVOL-AI | RGB Composite | {year}")
    plt.axis("off")
    plt.savefig(out / f"rgb_{year}.png", dpi=180, bbox_inches="tight")
    plt.close()

# Calculate visible-band changes
changes = {}

for band in ["B02", "B03", "B04"]:
    a = data["2024"]["bands"][band]
    b = data["2025"]["bands"][band]

    diff = np.full(a.shape, np.nan, dtype=np.float32)
    diff[common] = (b[common] - a[common]) / 10000

    changes[band] = diff

    print(
        band,
        "MEAN CHANGE:",
        round(float(np.nanmean(diff)), 5)
    )

# Save RGB difference visualization
fig, axes = plt.subplots(1, 3, figsize=(15, 5))

for ax, band in zip(axes, ["B02", "B03", "B04"]):
    im = ax.imshow(changes[band], cmap="RdBu_r", vmin=-0.3, vmax=0.3)
    ax.set_title(f"{band} Reflectance Change")
    ax.axis("off")
    fig.colorbar(im, ax=ax, fraction=0.046)

plt.tight_layout()
plt.savefig(out / "spectral_change.png", dpi=180)
plt.close()

# Save common validity mask
profile.update(
    dtype="uint8",
    count=1,
    nodata=0,
    compress="lzw"
)

with rasterio.open(out / "common_mask.tif", "w", **profile) as dst:
    dst.write(common.astype("uint8"), 1)

print("\nPROCESSING COMPLETE")
print("OUTPUT DIRECTORY:", out.resolve())

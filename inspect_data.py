import rasterio
from pathlib import Path
import numpy as np

for p in Path("data/raw").glob("*.tif"):
    with rasterio.open(p) as ds:
        a = ds.read(1)
        valid = np.count_nonzero(a)
        print("\nFILE:", p.name)
        print("CRS:", ds.crs)
        print("BOUNDS:", ds.bounds)
        print("SIZE:", ds.width, ds.height)
        print("VALID PIXELS:", valid, "/", a.size)
        print("VALID %:", round(valid / a.size * 100, 2))

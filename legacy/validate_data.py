import rasterio
import numpy as np
from pathlib import Path

for p in sorted(Path("data/raw").glob("*.tif")):
    with rasterio.open(p) as ds:
        a = ds.read(1)
        mask = ds.read_masks(1) > 0

        print("\nFILE:", p.name)
        print("NODATA:", ds.nodata)
        print("DATA TYPE:", ds.dtypes[0])
        print("MASK VALID:", mask.sum(), "/", mask.size)
        print("NONZERO:", np.count_nonzero(a))
        
        if mask.any():
            v = a[mask]
            print("MIN:", v.min())
            print("MAX:", v.max())
            print("MEAN:", round(float(v.mean()), 3))
            print("PERCENTILES:", np.percentile(v, [5, 25, 50, 75, 95]))


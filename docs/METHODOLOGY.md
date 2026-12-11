# Methodology and interpretation

## Study area and acquisitions
The study area is an approximate 0.05° × 0.05° AOI centred near Goturdag, Azerbaijan (WGS84 bounds: 49.3346–49.3846°E, 39.9543–40.0043°N). The pipeline uses two Sentinel-2 L2A S2B acquisitions selected for full geometric AOI overlap:
- 2024-08-02: S2B, tile 39TUE, processing baseline scene ID recorded in `results/scene_inventory_v2.csv`.
- 2025-08-27: S2B, tile 39TUE, processing baseline scene ID recorded in `results/scene_inventory_v2.csv`.

These acquisitions replace the nominal target dates 2024-08-05 and 2025-08-30 because the exact-date R092 scenes had very low valid AOI coverage. Each selected date is three days before its nominal target. Results must be labelled with the actual acquisition dates.

## Inputs and alignment
The 2024-08-02 B02 raster is the reference grid. Other bands and dates are warped to this grid. Reflectance rasters use bilinear interpolation; categorical SCL uses nearest-neighbour interpolation. Raster validity masks are intersected across available bands for each acquisition.

## Quality masking
When SCL is available, only classes 4 (vegetation), 5 (bare soil) and 6 (water) are retained. This excludes cloud, cirrus, shadow, snow and unclassified pixels. The AOI-specific clear-pixel coverage is reported in `outputs/data_quality.csv`. Whole-scene cloud percentage and geometric footprint overlap are not substitutes for this per-pixel quality assessment.

## Spectral indices
NDVI = (B08 - B04) / (B08 + B04).  
NDWI = (B03 - B08) / (B03 + B08).  
NDMI = (B08 - B11) / (B08 + B11).  
BSI = ((B11 + B04) - (B08 + B02)) / ((B11 + B04) + (B08 + B02)).  
Only indices available at both dates are compared.

## Unsupervised grouping
Available date-specific bands and inter-date differences, plus available index differences, are standardized and grouped with K-Means (k ≤ 3, random_state=42, n_init=20). Labels have no intrinsic geological meaning; they are exploratory spectral similarity groups.

## Area calculation
Pixel area is derived from the raster affine transform determinant. Cluster area is the area assigned to each spectral group and must not be reported as mudflow area.

## Limitations
A two-date comparison cannot isolate seasonal, atmospheric, illumination, moisture or land-cover effects from geological change. No displacement, eruption, flow depth or hazard probability is estimated. Geological conclusions require multi-date analysis, independent field observations and geological interpretation. This prototype is not an operational hazard-warning system.


## Radiometric processing

Both Sentinel-2 L2A acquisitions use Processing Baseline 05.11.
For these scenes, surface reflectance is calculated as:

`BOA reflectance = (DN - 1000) / 10000`

Zero-valued pixels are treated as NoData. The analysis uses a common
valid-pixel mask and applies SCL classes 4, 5 and 6. Band alignment
uses bilinear resampling for reflectance bands and nearest-neighbour
resampling for the categorical SCL layer.

The acquisitions are 2024-08-02 and 2025-08-27, three days earlier
than the nominal target dates. Results describe spectral differences
and unsupervised clusters; they do not establish mudflow occurrence,
ground displacement, or hazard probability.

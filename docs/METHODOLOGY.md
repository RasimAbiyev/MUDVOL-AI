# Methodology and interpretation

## Inputs and alignment
The analysis uses the 2024-08-05 B02 GeoTIFF as the reference grid. Other available date/band rasters are warped to that grid. Reflectance rasters use bilinear interpolation; categorical SCL uses nearest-neighbour interpolation. Raster validity masks are intersected across all available bands for each acquisition.

## Quality masking
When an SCL raster is available, only classes 4 (vegetation), 5 (bare soil) and 6 (water) are retained. This is a deliberately conservative mask; it is not a substitute for inspecting scene-specific quality. If SCL is missing, only source raster validity masks are applied and the dashboard warns about this.

## Indices
NDVI = (B08 - B04) / (B08 + B04).
NDWI = (B03 - B08) / (B03 + B08).
NDMI = (B08 - B11) / (B08 + B11).
BSI = ((B11 + B04) - (B08 + B02)) / ((B11 + B04) + (B08 + B02)).
Only indices supported by the bands available on both dates are computed.

## Unsupervised grouping
Available date-specific bands and inter-date differences, plus available index differences, are standardized and grouped with K-Means (k <= 3, random_state=42, n_init=20). Labels have no intrinsic geological meaning. They are exploratory spectral similarity groups.

## Area calculation
Pixel area is derived from the raster affine transform determinant. Cluster area describes the number of valid pixels assigned to each spectral group; it must not be reported as mudflow area.

## Limitations
A two-date comparison cannot isolate seasonal, atmospheric, illumination, moisture or land-cover effects from geological change. Low valid-pixel coverage makes the comparison especially unreliable. No displacement, eruption, flow depth or hazard probability is estimated. Geological conclusions require multi-date analysis, validated cloud/shadow masks, field observations and independent geological interpretation.

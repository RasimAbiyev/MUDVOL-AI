# MUDVOL-AI: Methodology and Interpretation

## 1. Study area and satellite acquisitions

The study area is an approximately 0.05-degree by 0.05-degree
area centred near Goturdag, Azerbaijan.

The analysis uses two Sentinel-2B Level-2A acquisitions:

- 2024-08-02: S2B, tile 39TUE.
- 2025-08-27: S2B, tile 39TUE.

These acquisitions are three days earlier than the nominal target
dates of 2024-08-05 and 2025-08-30. Results must use the actual
acquisition dates.

## 2. Input data and preprocessing

The input bands are B02, B03, B04, B08, B11 and the Scene
Classification Layer (SCL).

The 2024-08-02 B02 raster defines the reference grid.
Reflectance bands are aligned using bilinear resampling.
Categorical SCL data are aligned using nearest-neighbour resampling.

Both acquisitions use Sentinel-2 Processing Baseline 05.11.
BOA reflectance is calculated as:

`Reflectance = (DN - 1000) / 10000`

Zero-valued pixels are treated as NoData.

## 3. Quality masking

SCL classes 4, 5 and 6 are retained:
- Class 4: Vegetation
- Class 5: Not vegetated
- Class 6: Water

Cloud, cirrus, shadow, snow and unclassified pixels are excluded.

The common valid-pixel mask is applied to both dates.
AOI-specific valid coverage is reported in
`outputs/data_quality.csv`.

## 4. Spectral indices

The analysis calculates:

- NDVI = (B08 - B04) / (B08 + B04)
- NDWI = (B03 - B08) / (B03 + B08)
- NDMI = (B08 - B11) / (B08 + B11)
- BSI = ((B11 + B04) - (B08 + B02)) /
  ((B11 + B04) + (B08 + B02))

Index differences are calculated between the two acquisitions.

## 5. Unsupervised clustering

The feature matrix contains date-specific spectral bands,
inter-date band differences and available index differences.

Features are standardized before K-Means clustering.
The configuration uses up to three clusters, random_state=42
and n_init=20.

Cluster labels represent spectral similarity groups only.
They do not represent verified geological classes or mudflow labels.

## 6. Spatial analysis

The raster grid uses EPSG:32639 and a nominal 10-metre pixel size.
Pixel area is derived from the affine transformation.

Cluster area represents the mapped footprint of each spectral
group, not the area of a confirmed mudflow.

## 7. Results and limitations

The current analysis contains 245,157 common valid pixels.
The four spectral indices show measurable differences between
the two acquisition dates.

However, a two-date comparison cannot independently distinguish
geological changes from seasonal, atmospheric, illumination,
moisture or land-cover effects.

The project does not estimate ground displacement, eruption
probability, flow depth or hazard probability.

Independent field observations, geological interpretation and
multi-date validation are required before geological conclusions
can be established.

MUDVOL-AI is an exploratory research prototype, not an operational
mudflow detection or hazard-warning system.

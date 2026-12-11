# MUDVOL-AI — Research Presentation Outline

## Slide 1 — Title
**MUDVOL-AI: Exploratory Sentinel-2 Spectral-Change Analysis of the Goturdag Mud-Volcano Area, Azerbaijan**  
Rasim Abiyev | Independent Researcher  
Repository: https://github.com/RasimAbiyev/MUDVOL-AI

## Slide 2 — Research motivation
- Mud-volcano landscapes are dynamic and difficult to monitor consistently over large areas.
- Multispectral satellite imagery offers repeatable surface observations.
- Spectral differences are not automatically geological changes; confounding factors must be acknowledged.

## Slide 3 — Study data
- Sentinel-2B Level-2A, tile 39TUE.
- 2 August 2024 and 27 August 2025.
- Bands: B02, B03, B04, B08, B11 and SCL.
- Both products use Processing Baseline 05.11.
- Dates are actual acquisitions, three days earlier than original nominal targets.

## Slide 4 — Processing pipeline
- PB 05.11 BOA reflectance: (DN − 1000) / 10000.
- DN=0 treated as no-data.
- Reflectance alignment to common 10 m grid.
- SCL classes 4, 5, 6 retained.
- Common valid mask: 245,157 pixels.

## Slide 5 — Spectral features
- NDVI: vegetation-related contrast.
- McFeeters NDWI: green–NIR water-related contrast.
- NDMI: NIR–SWIR moisture-related contrast.
- BSI: bare-soil-related spectral contrast.
- Nineteen standardized features used in clustering.

## Slide 6 — Unsupervised clustering
- K-Means with three clusters.
- Cluster 1: 39.25%.
- Cluster 2: 35.56%.
- Cluster 3: 25.20%.
- These are spectral-similarity groups, not geological classes.

## Slide 7 — Descriptive index differences
- BSI: +0.001460.
- NDMI: −0.004241.
- NDVI: −0.013892.
- McFeeters NDWI: +0.010455.
- Differences are descriptive and do not identify causal processes.

## Slide 8 — Reproducibility and software
- Python geospatial pipeline.
- Streamlit dashboard.
- GeoTIFF, CSV, JSON and PNG outputs.
- Automated tests and final audit.
- Open repository with methodology and working manuscript.

## Slide 9 — Limitations
- Only two dates.
- Seasonal and environmental confounding.
- SCL mask includes vegetation and water.
- Spatial autocorrelation.
- No independent field or geological ground truth.
- No displacement or hazard model.

## Slide 10 — Conclusion and next research phase
- A reproducible exploratory spectral-analysis workflow has been implemented.
- The results provide a baseline, not a validated mudflow map.
- Next: multi-date time series, AOI-specific quality assessment, geological field validation, and clustering sensitivity analysis.

**Presentation wording:** Do not use “mudflow detected”, “eruption predicted”, “hazard probability”, or “ground displacement measured”. Use “spectral differences”, “unsupervised spectral clusters”, and “exploratory analysis”.

# MUDVOL-AI v2.0

Exploratory Sentinel-2 L2A spectral-change analysis for the Goturdag mud-volcano area, Azerbaijan.

## Run locally
```powershell
python -m pip install -r requirements.txt
python run_analysis.py
python -m streamlit run app.py
```

## Inputs
Put GeoTIFF bands in `data/raw/`. Filenames must include the acquisition date and band token:
- 2024: `20240805` and 2025: `20250830`
- Required: B02, B03, B04
- Optional: B08, B11, SCL

The pipeline aligns all inputs to the 2024 B02 grid. Reflectance bands are resampled bilinearly; SCL is nearest-neighbour. SCL classes 4, 5 and 6 are retained when SCL is available. NDVI and NDWI require B08; NDMI and BSI require B08 and B11.

## Outputs
GeoTIFF masks and clusters, PNG maps, CSV data-quality/cluster/geospatial/index tables, and JSON run metadata are written to `outputs/`.

## Scientific limits
K-Means groups are spectral similarity clusters, not verified mudflow labels. The valid common footprint is not mudflow area. The committed 2025 scene previously had only 0.62% valid coverage, making comparison weak. SCL masking is conditional on SCL files being provided. Seasonal, atmospheric, illumination and moisture differences can affect reflectance. No displacement is measured. Independent geological/field validation and adequate cloud-free scenes are necessary before geological conclusions.

This is a research prototype, not a hazard-warning system.

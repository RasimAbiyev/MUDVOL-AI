# MUDVOL-AI v2.2

Exploratory Sentinel-2 L2A spectral-change analysis for the Goturdag mud-volcano area, Azerbaijan.

## Run locally (Windows PowerShell)
```powershell
git pull origin main
python -m pip install -r requirements.txt
python download_sentinel2.py
python -m mudvol run          # or: python run_analysis.py
python -m mudvol audit        # consistency checks on outputs/
python -m unittest discover -s tests -t . -v
python -m streamlit run app.py
```

## Satellite acquisitions
The pipeline uses two pinned Sentinel-2 L2A acquisitions selected for full geometric coverage of the study AOI and consistent S2B platform:
- 2024-08-02: `S2B_MSIL2A_20240802T072619_R049_T39TUE_20240802T085501`
- 2025-08-27: `S2B_MSIL2A_20250827T072619_R049_T39TUE_20250827T082849`

These are near-date replacements for the original nominal targets (2024-08-05 and 2025-08-30), each shifted by three days. They must not be described as observations from the original dates. The downloader validates at least 99.5% AOI polygon-footprint overlap before downloading. Geometric overlap does not guarantee cloud-free pixels; inspect the AOI-specific valid coverage and SCL mask in the generated quality table.

## Inputs and processing
The downloader fetches B02, B03, B04, B08, B11 and SCL from Microsoft Planetary Computer STAC. Files are stored in `data/raw/`; the selected item IDs and scene metadata are written to `results/scene_inventory_v2.csv`. The analysis aligns all bands to the 2024-08-02 B02 grid. Reflectance bands are resampled bilinearly; SCL is nearest-neighbour. SCL classes 4, 5 and 6 are retained. NDVI and NDWI require B08; NDMI and BSI require B08 and B11.

## Outputs
GeoTIFF masks and clusters, PNG maps, CSV data-quality/cluster/geospatial/index tables, and JSON run metadata are written to `outputs/`. The Streamlit dashboard can generate a PDF summary and download outputs.

## Scientific limits
K-Means groups are spectral similarity clusters, not verified mudflow labels. Cluster area is not mudflow area. A two-date comparison cannot isolate seasonal, atmospheric, illumination, moisture or land-cover effects. No displacement, eruption, flow depth or hazard probability is estimated. Geological conclusions require multi-date analysis, independent field observations and geological validation.

This is a research prototype, not a hazard-warning system.

## Radiometric scaling

Both Sentinel-2 L2A scenes use Processing Baseline 05.11. BOA surface
reflectance is calculated as `(DN - 1000) / 10000`. Zero-valued pixels
are treated as NoData before analysis. This correction is applied to
reflectance bands; SCL remains categorical data.

## Research manuscript

A working research manuscript and submission-readiness checklist are available in [`paper/`](paper/). The draft reports the current exploratory results and explicitly distinguishes spectral-similarity clusters from validated mudflow observations. It is not yet a peer-reviewed or submission-ready paper; see [`paper/FINALIZATION_CHECKLIST.md`](paper/FINALIZATION_CHECKLIST.md) for remaining validation and editorial tasks.

## Repository layout

- `mudvol/` — pipeline package (`radiometry`, `raster_io`, `pipeline`, `audit`, `cli`).
- `tests/` — radiometry/index unit tests and a synthetic-GeoTIFF end-to-end test.
- `app.py` — Streamlit dashboard; `download_sentinel2.py` — scene retrieval.
- `legacy/` — superseded scripts kept for provenance (see `legacy/README.md`).

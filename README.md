MUDVOL-AI
=========

Satellite-Based Mud Volcano Change Analysis

Study Area: Goturdag, Azerbaijan
Satellite: Sentinel-2 L2A
Observation Dates:
- 2024-08-05
- 2025-08-30

FEATURES
--------
- Sentinel-2 raster processing
- Spectral change analysis
- K-Means unsupervised clustering
- Geospatial analysis
- Anomaly visualization
- GeoTIFF export
- CSV export
- PDF research report
- Streamlit dashboard

TECHNOLOGIES
------------
Python
Rasterio
NumPy
Pandas
Scikit-learn
Matplotlib
SciPy
Streamlit
ReportLab

INSTALLATION
------------
pip install -r requirements.txt

RUN
---
streamlit run app.py

SCIENTIFIC LIMITATIONS
---------------------
The current analysis uses visible bands B02, B03 and B04.

The 2025 image has limited valid pixel coverage (0.62%).
K-Means clusters represent spectral similarity, not confirmed
mudflow events.

Additional spectral bands, cloud masking, independent
validation and geological ground truth are required.

PROJECT STATUS
--------------
Research Prototype v1.0

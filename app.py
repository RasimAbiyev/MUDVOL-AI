import streamlit as st
import rasterio
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path
from io import BytesIO
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4

ROOT = Path(__file__).parent
OUT = ROOT / "outputs"
RAW = ROOT / "data" / "raw"

st.set_page_config(
    page_title="MUDVOL-AI",
    page_icon="🌋",
    layout="wide"
)

st.title("MUDVOL-AI")
st.subheader("Satellite-Based Mud Volcano Change Analysis")
st.caption("Goturdag | Sentinel-2 | 2024-2025")

# Load results
cluster_file = OUT / "cluster_statistics.csv"
geo_file = OUT / "geospatial_analysis.csv"
map_file = OUT / "final_change_map.png"
spectral_file = OUT / "spectral_change.png"

if not all(p.exists() for p in [
    cluster_file, geo_file, map_file
]):
    st.error("Analysis outputs are missing. Run the processing pipeline first.")
    st.stop()

clusters = pd.read_csv(cluster_file)
geo = pd.read_csv(geo_file)

# Source coverage
coverage = {}

for year, date in [
    ("2024", "20240805"),
    ("2025", "20250830")
]:
    f = next(RAW.glob(f"*{date}*B02.tif"), None)

    if f:
        with rasterio.open(f) as ds:
            coverage[year] = (
                int((ds.read_masks(1) > 0).sum()),
                ds.width * ds.height
            )

common_pixels = 0

mask_file = OUT / "common_mask.tif"

if mask_file.exists():
    with rasterio.open(mask_file) as ds:
        common_pixels = int(ds.read(1).sum())

# Dashboard
st.header("Project Dashboard")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Common Valid Pixels", f"{common_pixels:,}")
c2.metric("Analyzed Area", f"{geo.area_hectares.sum():.2f} ha")
c3.metric("Spectral Clusters", len(clusters))
c4.metric("Connected Components", int(geo.connected_components.sum()))

st.divider()

# Data coverage
st.header("Satellite Data Quality")

coverage_df = pd.DataFrame([
    {
        "Year": year,
        "Valid Pixels": valid,
        "Total Pixels": total,
        "Coverage (%)": round(valid / total * 100, 2)
    }
    for year, (valid, total) in coverage.items()
])

st.dataframe(coverage_df, use_container_width=True)

st.warning(
    "The 2025 image has only 0.62% valid coverage. "
    "Results are preliminary and should not be interpreted "
    "as confirmed mudflow detection."
)

# Maps
st.header("Geospatial Analysis")

left, right = st.columns(2)

with left:
    st.subheader("Change Cluster Map")
    st.image(str(map_file), use_container_width=True)

with right:
    if spectral_file.exists():
        st.subheader("Spectral Change")
        st.image(str(spectral_file), use_container_width=True)

# Cluster statistics
st.header("Machine Learning Results")

st.dataframe(clusters, use_container_width=True)

st.bar_chart(
    clusters.set_index("cluster")["percentage"]
)

# Geospatial statistics
st.header("Geospatial Statistics")

st.dataframe(geo, use_container_width=True)

st.bar_chart(
    geo.set_index("cluster")["area_hectares"]
)

# Downloads
st.header("Export Results")

for filename, label in [
    ("change_clusters.tif", "Cluster GeoTIFF"),
    ("common_mask.tif", "Common Validity Mask"),
    ("cluster_statistics.csv", "Cluster Statistics CSV"),
    ("geospatial_analysis.csv", "Geospatial Analysis CSV"),
    ("final_change_map.png", "Final Map"),
    ("spectral_change.png", "Spectral Change Map"),
]:
    path = OUT / filename

    if path.exists():
        st.download_button(
            label=f"Download {label}",
            data=path.read_bytes(),
            file_name=filename,
            key=filename
        )

# PDF report
def generate_report():
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4
    )

    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(
        "MUDVOL-AI Research Report",
        styles["Title"]
    ))

    story.append(Spacer(1, 15))

    story.append(Paragraph(
        "Study Area: Goturdag, Azerbaijan",
        styles["Heading2"]
    ))

    story.append(Paragraph(
        "Satellite observations: 05 August 2024 and "
        "30 August 2025.",
        styles["Normal"]
    ))

    story.append(Spacer(1, 15))

    story.append(Paragraph(
        "Data Quality",
        styles["Heading2"]
    ))

    quality = [
        ["Year", "Valid Pixels", "Coverage (%)"]
    ]

    for year, (valid, total) in coverage.items():
        quality.append([
            year,
            str(valid),
            str(round(valid / total * 100, 2))
        ])

    story.append(Table(quality))
    story.append(Spacer(1, 15))

    story.append(Paragraph(
        "Machine Learning Results",
        styles["Heading2"]
    ))

    table_data = [
        ["Cluster", "Pixels", "Percentage"]
    ]

    for _, row in clusters.iterrows():
        table_data.append([
            str(int(row["cluster"])),
            str(int(row["pixels"])),
            str(round(row["percentage"], 2))
        ])

    story.append(Table(table_data))
    story.append(Spacer(1, 15))

    story.append(Paragraph(
        "Geospatial Results",
        styles["Heading2"]
    ))

    geo_data = [
        ["Cluster", "Area (ha)", "Components"]
    ]

    for _, row in geo.iterrows():
        geo_data.append([
            str(int(row["cluster"])),
            str(row["area_hectares"]),
            str(int(row["connected_components"]))
        ])

    story.append(Table(geo_data))
    story.append(Spacer(1, 20))

    story.append(Paragraph(
        "Scientific Limitations",
        styles["Heading2"]
    ))

    story.append(Paragraph(
        "The analysis uses visible Sentinel-2 bands B02, B03 "
        "and B04. K-Means identifies spectral similarity groups, "
        "not confirmed mudflow events. The 2025 observation "
        "has limited valid pixel coverage. Cloud contamination, "
        "surface conditions, atmospheric effects and acquisition "
        "differences may influence the results. Independent "
        "validation and additional spectral bands are required "
        "before geological interpretations or hazard conclusions.",
        styles["BodyText"]
    ))

    story.append(Spacer(1, 15))

    story.append(Paragraph(
        "Generated automatically by MUDVOL-AI v1.0",
        styles["Italic"]
    ))

    doc.build(story)
    buffer.seek(0)

    return buffer.getvalue()


st.header("Scientific Report")

if st.button("Generate PDF Research Report"):
    pdf = generate_report()

    st.download_button(
        "Download MUDVOL-AI Research Report",
        data=pdf,
        file_name="MUDVOL_AI_Research_Report.pdf",
        mime="application/pdf"
    )

st.divider()

st.caption(
    "MUDVOL-AI v1.0 | Research Prototype | "
    "Sentinel-2 Geospatial Analysis"
)

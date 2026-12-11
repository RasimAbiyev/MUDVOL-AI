from pathlib import Path
from io import BytesIO
import json

import pandas as pd
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"

st.set_page_config(page_title="MUDVOL-AI v2.1", page_icon="🌋", layout="wide")
st.title("MUDVOL-AI")
st.subheader("Sentinel-2 spectral change analysis | Goturdag, Azerbaijan")
st.caption("Research prototype v2.0 — unsupervised spectral analysis, not a validated mudflow detector.")

if st.button("Run full analysis pipeline", type="primary"):
    import subprocess, sys
    result = subprocess.run([sys.executable, str(ROOT / "run_analysis.py")], cwd=ROOT, capture_output=True, text=True)
    if result.returncode == 0:
        st.success("Analysis completed. Refreshing dashboard.")
        st.rerun()
    else:
        st.error("Pipeline failed.")
        st.code(result.stderr[-5000:] or result.stdout[-5000:])

required = ["cluster_statistics.csv", "geospatial_analysis.csv", "data_quality.csv", "analysis_metadata.json"]
missing = [x for x in required if not (OUT / x).exists()]
if missing:
    st.warning("Outputs are not ready. Click 'Run full analysis pipeline'. Missing: " + ", ".join(missing))
    st.stop()

clusters = pd.read_csv(OUT / "cluster_statistics.csv")
geo = pd.read_csv(OUT / "geospatial_analysis.csv")
quality = pd.read_csv(OUT / "data_quality.csv")
indices_path = OUT / "index_change.csv"
indices = pd.read_csv(indices_path) if indices_path.exists() else pd.DataFrame()
meta = json.loads((OUT / "analysis_metadata.json").read_text(encoding="utf-8"))

a, b, c, d = st.columns(4)
a.metric("Common valid pixels", f'{meta["common_valid_pixels"]:,}')
c.metric("Clustered pixels", f'{meta["clustered_pixels"]:,}')
b.metric("Spectral clusters", len(clusters))
d.metric("Mapped footprint", f'{geo["area_hectares"].sum():.2f} ha')
st.info("Mapped footprint is the area of valid clustered pixels, not an estimate of mudflow area.")

st.header("Data quality")
st.dataframe(quality, width="stretch", hide_index=True)
if (quality["valid_coverage_percent"] < 10).any():
    st.warning("At least one acquisition has less than 10% valid coverage. Treat all change results as highly preliminary.")
if not quality["scl_cloud_mask_applied"].all():
    st.warning("SCL cloud/shadow masking was not available for every date. Provide SCL GeoTIFFs to enable it.")

left, right = st.columns(2)
with left:
    st.subheader("Exploratory spectral clusters")
    p = OUT / "final_change_map.png"
    if p.exists(): st.image(str(p), width="stretch")
with right:
    st.subheader("Band reflectance change")
    p = OUT / "spectral_change.png"
    if p.exists(): st.image(str(p), width="stretch")

st.header("Machine-learning summary")
st.dataframe(clusters, width="stretch", hide_index=True)
st.bar_chart(clusters.set_index("cluster")["percentage"])
st.header("Geospatial summary")
st.dataframe(geo, width="stretch", hide_index=True)
st.header("Spectral indices")
if indices.empty:
    st.warning("NDVI, NDWI, NDMI and BSI are unavailable until the corresponding B08/B11 input bands are supplied for both dates.")
else:
    st.dataframe(indices, width="stretch", hide_index=True)

st.header("Run metadata")
st.json(meta)

st.header("Downloads")
for name in ["change_clusters.tif", "common_mask.tif", "cluster_statistics.csv", "geospatial_analysis.csv", "data_quality.csv", "index_change.csv", "analysis_metadata.json", "final_change_map.png", "spectral_change.png"]:
    p = OUT / name
    if p.exists():
        st.download_button(f"Download {name}", data=p.read_bytes(), file_name=name, key=name)

def make_pdf():
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("MUDVOL-AI v2.0 — Research Report", styles["Title"]),
        Spacer(1, 12),
        Paragraph("Study area: Goturdag, Azerbaijan. Satellite: Sentinel-2 L2A.", styles["BodyText"]),
        Paragraph("Acquisitions: 2024-08-02 and 2025-08-27 (near-date replacements for original target dates).", styles["BodyText"]),
        Spacer(1, 12),
        Paragraph("Data quality", styles["Heading2"]),
    ]
    q = [["Year", "Date", "Valid pixels", "Coverage %", "SCL masked"]]
    for _, r in quality.iterrows():
        q.append([str(r.year), str(r.date), str(r.valid_pixels), str(r.valid_coverage_percent), str(r.scl_cloud_mask_applied)])
    story.append(Table(q, repeatRows=1, style=TableStyle([("BACKGROUND",(0,0),(-1,0),colors.lightgrey),("GRID",(0,0),(-1,-1),0.4,colors.grey),("FONTSIZE",(0,0),(-1,-1),8)])))
    story += [Spacer(1, 12), Paragraph("Cluster statistics", styles["Heading2"])]
    story.append(Table([list(clusters.columns)] + clusters.astype(str).values.tolist(), repeatRows=1, style=TableStyle([("BACKGROUND",(0,0),(-1,0),colors.lightgrey),("GRID",(0,0),(-1,-1),0.4,colors.grey),("FONTSIZE",(0,0),(-1,-1),7)])))
    story += [Spacer(1, 12), Paragraph("Geospatial summary", styles["Heading2"])]
    story.append(Table([list(geo.columns)] + geo.astype(str).values.tolist(), repeatRows=1, style=TableStyle([("BACKGROUND",(0,0),(-1,0),colors.lightgrey),("GRID",(0,0),(-1,-1),0.4,colors.grey),("FONTSIZE",(0,0),(-1,-1),7)])))
    story += [Spacer(1, 12), Paragraph("Interpretation and limitations", styles["Heading2"]),
      Paragraph("K-Means labels are unsupervised spectral similarity groups, not confirmed mudflow events. The common valid pixel footprint is not a mudflow area estimate. Cloud/shadow masking is applied only where SCL input rasters are available. Missing B08/B11 bands prevent calculation of the related vegetation/moisture indices. Seasonal, atmospheric, illumination and surface-moisture differences may affect spectral changes. No ground displacement is measured. Independent geological and field validation, suitable cloud-free acquisitions and adequate spatial coverage are required before geological conclusions.", styles["BodyText"]),
      Spacer(1, 8), Paragraph("Generated by MUDVOL-AI v2.0. Research prototype; not an operational hazard-warning system.", styles["Italic"])]
    doc.build(story)
    return buf.getvalue()

if st.button("Generate PDF research report"):
    st.download_button("Download PDF report", data=make_pdf(), file_name="MUDVOL_AI_v2_Research_Report.pdf", mime="application/pdf")

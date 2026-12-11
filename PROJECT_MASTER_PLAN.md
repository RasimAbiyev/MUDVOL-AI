# MUDVOL-AI — Master Research Plan and Completion Tracker

**Status date:** 2026-12-11  
**Repository:** RasimAbiyev/MUDVOL-AI  
**Research status:** Goturdag Sentinel-2 pilot implemented; the original three-volcano, multi-sensor research programme is not yet complete.

## 1. Research objective

Develop a reproducible, multi-volcano remote-sensing workflow to investigate surface spectral change and, where suitable radar/time-series evidence exists, ground deformation and mud-breccia flow movement at Azerbaijani mud volcanoes. Keep spectral change, surface displacement, eruption activity, and hazard interpretation as separate evidence classes. Do not label spectral clusters as mudflows or infer hazard probability without independent validation.

## 2. Original staged geographic scope

### Pilot group — required
1. Goturdag — existing Sentinel-2 pilot.
2. Lokbatan — not yet processed in this repository.
3. Bozdaq Gobu — not yet processed in this repository.

Run the same documented workflow for all three, while allowing sensor-specific processing and acquisition dates to differ where necessary. Build comparable time windows and document data gaps.

### Expansion group — conditional
After the pilot workflow is stable and validated, expand toward the 47-volcano inventory used in the 2026 regional creeping-flow literature. This is a separate scale-up phase, not a completed deliverable. Reconcile volcano names, coordinates, boundaries, and inventory provenance before processing.

## 3. Data streams and current status

| Data stream | Intended use | Current status |
|---|---|---|
| Sentinel-2 L2A | Optical reflectance, spectral indices, land-cover/surface change | Implemented for Goturdag only |
| Sentinel-1 SAR | Radar time series; coherence and InSAR deformation where geometry/coherence permit | Not integrated |
| Seismic/eruption records | Event chronology and temporal cross-checks | Not integrated |
| Rainfall | Environmental covariate and event-context analysis | Not integrated |
| Temperature | Environmental covariate and seasonal context | Not integrated |
| DEM/topography | Slope, flow direction/context, terrain covariates | Not integrated as a complete cross-site analysis |
| Historical high-resolution imagery / published field observations | Independent contextual validation of mapped flow movement | Literature review started; systematic validation dataset not assembled |
| Field/GNSS observations | Ground validation where accessible | Not available in current project |

## 4. Implemented Goturdag optical pilot

- Sentinel-2B L2A scenes: 2024-08-02 and 2025-08-27.
- CRS EPSG:32639; 10 m analysis grid; 563 × 437 pixels.
- PB 05.11 BOA reflectance conversion: (DN - 1000) / 10000; DN <= 0 treated as invalid.
- SCL classes 4, 5, 6 retained; document that this mask is not a bare-soil-only mask.
- Bands B02, B03, B04, B08, B11; B11 resampled from 20 m to 10 m.
- Indices: NDVI, McFeeters NDWI, NDMI, BSI.
- 245,157 common valid pixels; 19-feature input; three K-Means spectral clusters.
- Five unit tests passed; compilation passed; Streamlit dashboard runs.
- Interpretation is exploratory spectral similarity/change only. It does not establish mudflow displacement, eruption, or hazard.

## 5. Work packages and acceptance criteria

### WP0 — Reproducibility and repository hygiene
- Keep the canonical pipeline and tests unambiguous.
- Verify tracked raw data, outputs, backup scripts, and metadata.
- Ensure README, methodology, citations, and output metadata agree.
- Acceptance: clean reproducible run from documented environment; CI passes; no unexplained generated/raw files committed.

### WP1 — Literature and novelty audit
- Review prior Azerbaijan mud-volcano studies on optical remote sensing, SAR/InSAR, creep, geomorphology, seismicity, and eruption monitoring.
- Build a claim-to-evidence table for each proposed novelty statement.
- Explicitly compare against Fenske, Brož & Mazzini (2026), Ahadov et al. (2025), and other relevant prior work.
- Acceptance: no “first in Azerbaijan/world” claim unless a documented systematic search supports a narrowly defined novelty claim.

### WP2 — Three-volcano inventory and AOIs
- Verify authoritative names, coordinates, outlines, and source provenance for Goturdag, Lokbatan, Bozdaq Gobu.
- Define both volcano-edifice AOIs and relevant mud-flow footprints where available; do not substitute a broad rectangular crop for a geological boundary without disclosure.
- Acceptance: versioned GeoJSON/CSV inventory with CRS, source, uncertainty, and date.

### WP3 — Sentinel-2 multi-temporal optical pipeline
- Acquire and quality-check a consistent multi-date archive for all three pilot volcanoes.
- Use consistent BOA scaling, cloud/shadow masking, co-registration checks, resolution handling, indices, and valid-pixel reporting.
- Compare seasonal windows and multi-year trajectories rather than relying only on one image pair.
- Acceptance: per-site/per-date rasters, metadata, quality metrics, and reproducible tables/figures.

### WP4 — Sentinel-1 radar and deformation
- Acquire Sentinel-1 SLC data with suitable orbit geometry and temporal coverage.
- Evaluate orbit direction, baseline, coherence, atmospheric effects, decorrelation, and reference-area suitability.
- Produce InSAR displacement only where the data support it; otherwise report limitations and do not substitute optical clusters for deformation.
- Acceptance: documented radar quality assessment and validated displacement products or an evidence-based infeasibility report for each site.

### WP5 — Seismic and environmental context
- Identify accessible, citable seismic/eruption chronology and rainfall/temperature sources.
- Align temporal resolution and timestamps; record missingness and provenance.
- Test associations descriptively or statistically only where sample size and temporal coverage justify them.
- Acceptance: provenance-tracked time series and explicit limits; no causal claims from correlation alone.

### WP6 — Terrain and geomorphology
- Add suitable DEM-derived elevation, slope, aspect, and flow-direction context.
- Delineate flow footprints and compare observed movement only where stable features and image registration permit.
- Acceptance: terrain layers and morphometric metrics with resolution/error limitations.

### WP7 — Machine learning and baselines
- Keep K-Means as an exploratory baseline, not a detector.
- Compare with interpretable statistical/baseline methods and, only if adequate labels exist, supervised segmentation/classification.
- Consider PyTorch models only after creating a defensible labelled dataset and spatially independent train/validation/test splits.
- Prevent spatial leakage; report class imbalance and uncertainty.
- Acceptance: baseline comparison, reproducible evaluation, and no accuracy metric without reference labels.

### WP8 — Independent validation
- Assemble independent reference evidence from field observations, published mapped features, suitable historical imagery, GNSS/field measurements, or authoritative records.
- Distinguish validation of spectral change from validation of actual displacement.
- Acceptance: documented reference data, protocol, error metrics, and limitations. If unavailable, state that validation remains incomplete.

### WP9 — Three-site comparison and 47-site expansion
- Compare the three pilots using harmonized metrics and uncertainty.
- Only after WP0–WP8 acceptance, decide whether the 47-volcano scale-up is feasible and scientifically justified.
- Acceptance: cross-site comparison table and explicit inclusion/exclusion criteria; 47-site expansion only with verified inventory and consistent data coverage.

### WP10 — Scientific outputs
- Update the manuscript only after methods, data, and results are stable.
- Include reproducibility statement, data/code availability, limitations, and a transparent novelty statement.
- Produce final maps, figures, tables, report, and presentation from the same versioned results.
- Acceptance: manuscript internally consistent with code and outputs; no unsupported geological or hazard claims.

## 6. Immediate execution order

1. Freeze the current Goturdag pilot as baseline and audit repository consistency.
2. Verify the three pilot AOIs and data availability.
3. Build a shared multi-date Sentinel-2 pipeline for all three sites.
4. Run Lokbatan and Bozdaq Gobu; harmonize outputs with Goturdag.
5. Assess Sentinel-1 SLC/InSAR feasibility for each site.
6. Integrate seismic/eruption chronology, rainfall, temperature, and DEM where defensible data are available.
7. Complete validation and baseline comparisons.
8. Update the manuscript and final release package.
9. Consider the 47-volcano expansion after pilot acceptance.

## 7. Current completion statement

Completed: Goturdag two-date Sentinel-2 exploratory analysis, K-Means spectral clustering, four spectral indices, Streamlit dashboard, tests, methodology documentation, manuscript working draft, and presentation outline.

Not completed: Lokbatan and Bozdaq Gobu analyses; multi-year optical time series; Sentinel-1/InSAR; seismic/eruption, rainfall, and temperature integration; complete DEM/geomorphology workflow; independent validation; three-site comparison; 47-volcano expansion; final validated manuscript.

## 8. Key scientific references to reconcile

- Fenske, C., Brož, P., & Mazzini, A. (2026). “Mud volcano dynamics in Azerbaijan: the overlooked role of creeping mud flows in landscape evolution.” Earth Surface Dynamics, 14, 433–442. https://doi.org/10.5194/esurf-14-433-2026
- Ahadov, B., Fielding, E., & Kadirov, F. (2025). “Far-Field Earthquake-Induced Crustal Deformation and Mud Volcano Activity in Azerbaijan Based on the InSAR Technique.” Remote Sensing, 17(8), 1421. https://doi.org/10.3390/rs17081421

---
This tracker distinguishes work actually implemented from proposed work. A plan item is not complete merely because it appears in this document.

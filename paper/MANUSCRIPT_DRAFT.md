# Exploratory Sentinel-2 Spectral-Change Analysis of the Goturdag Mud-Volcano Area, Azerbaijan, Using Radiometrically Corrected Surface Reflectance and Unsupervised Clustering

**Author:** Rasim Abiyev  
**Affiliation:** Independent Researcher, Azerbaijan  
**Manuscript status:** Working draft; not peer reviewed  
**Software:** [MUDVOL-AI](https://github.com/RasimAbiyev/MUDVOL-AI)

## Abstract

Satellite observations can support the characterization of surface variability in geologically active landscapes, but spectral differences between acquisition dates are not, by themselves, evidence of a specific geomorphic process. This study presents an exploratory two-date analysis of the Goturdag mud-volcano area in Azerbaijan using Sentinel-2B Level-2A surface-reflectance imagery acquired on 2 August 2024 and 27 August 2025. Both products were generated with Processing Baseline 05.11. The processing workflow applies the corresponding BOA radiometric offset, excludes zero-valued no-data pixels, aligns five spectral bands to a common 10 m grid, derives four spectral indices, and groups standardized spectral features using K-Means clustering. The common valid analysis mask contains 245,157 pixels on a 563 × 437 grid in UTM zone 39N (EPSG:32639). The three resulting clusters occupy 39.25%, 35.56%, and 25.20% of the clustered pixels, respectively. Mean inter-date index differences are +0.001460 for the Bare Soil Index (BSI), −0.004241 for the Normalized Difference Moisture Index (NDMI), −0.013892 for the Normalized Difference Vegetation Index (NDVI), and +0.010455 for the McFeeters Normalized Difference Water Index (NDWI). These values describe differences between the selected observations and do not establish their geological cause. The workflow is reproducible and includes automated tests and a visual dashboard. Because the analysis uses only two dates and has no independent field validation, its clusters are interpreted strictly as spectral-similarity groups rather than mapped mudflows or verified geological units. The results provide a reproducible baseline for subsequent multi-temporal and field-validated investigation.

**Keywords:** Sentinel-2; mud volcano; Goturdag; Azerbaijan; surface reflectance; spectral indices; K-Means; remote sensing; exploratory change analysis.

## 1. Introduction

Mud volcanoes are geological systems in which mixtures of water, gas, and fine-grained sediment may reach the surface and modify local terrain. Satellite remote sensing offers repeatable observations over broad areas and can help identify spatial and temporal patterns that merit further geological investigation. Multispectral imagery is particularly useful for describing surface reflectance and vegetation- or moisture-related contrasts.

However, a change in multispectral reflectance is not uniquely attributable to mud-volcano activity. Differences may also arise from acquisition season, antecedent precipitation, soil moisture, vegetation state, illumination, atmospheric conditions, residual cloud or shadow contamination, and sensor-processing effects. A defensible analysis must therefore separate measurable spectral differences from interpretations about their causes.

This work documents an exploratory workflow for two Sentinel-2B Level-2A observations of the Goturdag area in Azerbaijan. The objectives are to: (1) apply consistent radiometric preprocessing to the selected scenes; (2) calculate common spectral indices and inter-date differences; (3) group the resulting feature vectors using unsupervised clustering; and (4) report the outputs with explicit limitations so that spectral clusters are not misrepresented as validated mudflow observations.

## 2. Study area and satellite data

The study area is an approximately 0.05° × 0.05° area centred near Goturdag, Azerbaijan, as defined by the project area of interest. The analysis uses two Sentinel-2B Level-2A products covering tile 39TUE:

| Acquisition date | Product identifier | Platform | Processing baseline |
|---|---|---|---|
| 2 August 2024 | S2B_MSIL2A_20240802T072619_R049_T39TUE_20240802T085501 | Sentinel-2B | 05.11 |
| 27 August 2025 | S2B_MSIL2A_20250827T072619_R049_T39TUE_20250827T082849 | Sentinel-2B | 05.11 |

The selected acquisitions are three days earlier than the original nominal target dates of 5 August 2024 and 30 August 2025. All reported dates in this manuscript refer to the actual acquisition dates, not the nominal targets.

The input layers are B02 (blue), B03 (green), B04 (red), B08 (near infrared), B11 (short-wave infrared), and the Scene Classification Layer (SCL). Sentinel-2 Level-2A products provide atmospherically corrected bottom-of-atmosphere reflectance and scene-classification information. The five reflectance bands are used as spectral features; B11 has a native 20 m spatial resolution and is resampled to the common 10 m analysis grid.

## 3. Methods

### 3.1 Radiometric correction

Both products use Processing Baseline 05.11. For these products, the BOA reflectance digital numbers include an additive offset of −1000 and a quantification value of 10,000. Reflectance is therefore calculated as:

\[
\rho = \frac{DN - 1000}{10000}
\]

Pixels with DN = 0 are treated as no-data and excluded. This correction is applied to reflectance bands, not to the categorical SCL layer. The offset treatment follows the Sentinel-2 Level-2A product documentation.

### 3.2 Grid alignment and quality masking

The 2 August 2024 B02 raster defines the reference grid. Reflectance bands are aligned using bilinear resampling, while the categorical SCL layer is resampled using nearest-neighbour interpolation. The analysis retains SCL classes 4, 5, and 6 (vegetation, not vegetated, and water) and excludes other classes. The common valid-pixel mask is applied to both dates so that inter-date comparisons use the same spatial support.

The retained SCL classes are not equivalent to a bare-soil-only mask. In particular, vegetation and water pixels may remain in the analysis. This is relevant when interpreting cluster composition and index differences.

### 3.3 Spectral indices

Four indices are calculated from the surface-reflectance bands:

\[
NDVI = \frac{B08-B04}{B08+B04}
\]

\[
NDWI = \frac{B03-B08}{B03+B08}
\]

\[
NDMI = \frac{B08-B11}{B08+B11}
\]

\[
BSI = \frac{(B11+B04)-(B08+B02)}{(B11+B04)+(B08+B02)}
\]

NDWI follows the green–near-infrared formulation proposed by McFeeters (1996). NDMI is used here as a near-infrared–short-wave-infrared moisture-related index. For each index, the inter-date difference is calculated as the 2025 value minus the 2024 value. Division-by-zero and invalid input cases are retained as invalid values rather than assigned artificial index values.

### 3.4 Unsupervised clustering

The feature matrix contains date-specific observations for the five spectral bands, inter-date differences for those bands, and four index-difference features, yielding 19 features per valid pixel. Features are standardized before K-Means clustering. The documented configuration uses three clusters, random_state = 42, and n_init = 20.

Cluster identifiers are arbitrary labels produced by an unsupervised algorithm. They indicate groups of pixels with similar values in the input feature space; they do not identify geological classes, mud deposits, active flows, or hazard zones. Cluster areas are calculated from the mapped pixel counts and nominal 100 m² pixel area, and are reported only as spectral-cluster footprints.

### 3.5 Implementation and reproducibility

The workflow is implemented in Python using rasterio, NumPy, pandas, scikit-learn, and related geospatial libraries. The repository includes the analysis pipeline, data downloader, Streamlit dashboard, methodology documentation, output tables and figures, and automated unit tests. The analysis grid is 563 × 437 pixels in EPSG:32639 with a nominal 10 m pixel size. The reproducibility instructions and exact input product identifiers are provided in the repository README.

## 4. Results

### 4.1 Analysis coverage

The common valid mask contains 245,157 pixels. The analysis grid contains 563 × 437 pixels. The valid-pixel count is the spatial sample used for the reported clustering and index summaries. Because neighbouring raster pixels are spatially autocorrelated, this count must not be interpreted as 245,157 independent statistical observations.

### 4.2 Cluster distribution

| Cluster | Pixel count | Share of clustered pixels | Approximate footprint |
|---|---:|---:|---:|
| 1 | 96,212 | 39.25% | 962.12 ha |
| 2 | 87,172 | 35.56% | 871.72 ha |
| 3 | 61,773 | 25.20% | 617.73 ha |

The footprint values describe the area assigned to each spectral-similarity cluster. They are not estimates of mudflow area or of any independently verified geological feature.

### 4.3 Mean inter-date index differences

| Index | Mean difference (2025 minus 2024) |
|---|---:|
| BSI | +0.001460 |
| NDMI | −0.004241 |
| NDVI | −0.013892 |
| McFeeters NDWI | +0.010455 |

These are descriptive means over the common valid analysis mask. They should not be interpreted as statistically significant trends or as evidence of a particular process. No inferential test is presented, and the two-date design does not separate seasonal or meteorological effects from possible surface changes.

### 4.4 Agreement with the earlier clustering run

A comparison between the earlier and corrected cluster outputs yielded an Adjusted Rand Index (ARI) of 0.91705. ARI is invariant to permutations of cluster labels and indicates strong agreement between the two partitions. It is a measure of consistency between runs, not a measure of geological accuracy or ground-truth classification performance.

## 5. Discussion

The workflow demonstrates a reproducible way to prepare two Sentinel-2B Level-2A acquisitions, calculate spectral-index differences, and summarize unsupervised spectral groups over the Goturdag study area. Explicit treatment of the Processing Baseline 05.11 radiometric offset is important because omitting the offset would change the reflectance values supplied to index calculations and clustering. A common valid-pixel mask also ensures that the two dates are compared over the same retained spatial support.

The observed mean index differences are small in magnitude. Their direction alone does not establish whether the surface became wetter, drier, more vegetated, or more exposed in a geological sense. The retained SCL classes include vegetation and water, and the feature matrix combines multiple spectral dimensions. Consequently, a cluster may reflect mixtures of land cover, moisture, illumination, and surface-material properties.

The ARI result shows that the corrected clustering partition is broadly consistent with the earlier run. This is useful as an implementation-consistency check, but it does not validate the clusters against field observations. Similarly, the cluster footprints quantify the spatial extent of algorithm-assigned groups only.

## 6. Limitations

Several limitations constrain interpretation:

1. **Two-date design.** Two acquisitions cannot establish a temporal trend or distinguish persistent change from short-term variability.
2. **Seasonal and environmental confounding.** Differences in vegetation phenology, precipitation, soil moisture, illumination, and atmospheric conditions may affect reflectance.
3. **SCL composition.** Retaining classes 4, 5, and 6 includes vegetation and water; the mask is not a bare-ground or mud-only mask.
4. **No independent ground truth.** No field mapping, geological inventory, or independently labelled mudflow polygons were used to validate the clusters.
5. **Spatial autocorrelation.** Adjacent pixels are not independent samples; pixel counts should not be used as independent replicates for significance testing.
6. **Resolution and resampling.** B11 is natively 20 m and is resampled to the 10 m reference grid; this does not create new 10 m SWIR information.
7. **No deformation or hazard model.** The workflow does not estimate ground displacement, flow depth, eruption probability, or hazard probability.

## 7. Conclusions and future work

This study presents an exploratory and reproducible Sentinel-2 spectral-change workflow for the Goturdag mud-volcano area. The pipeline applies Processing Baseline 05.11 radiometric correction, uses a common valid-pixel mask, calculates four spectral indices, and groups 19 standardized features into three spectral-similarity clusters. The analysis covers 245,157 common valid pixels and reports descriptive cluster and index summaries.

The results should be treated as a baseline for further investigation, not as a validated mudflow map. The next research phase should include a longer multi-temporal series, consistent seasonal comparisons, AOI-specific cloud and shadow quality assessment, independent geological interpretation, field observations or validated reference polygons, and sensitivity analysis of clustering parameters. Where the research question concerns ground motion, a separate deformation-analysis method and suitable validation data would be required.

## Data and code availability

The analysis code, methodology, and project documentation are publicly available in the MUDVOL-AI repository: https://github.com/RasimAbiyev/MUDVOL-AI. The repository documents the selected Sentinel-2 product identifiers and the workflow used to generate the reported outputs. Users should obtain the source imagery from the relevant Copernicus data access service or the Microsoft Planetary Computer STAC catalogue, subject to their terms.

## Author contributions

Rasim Abiyev developed the project workflow, implemented the analysis, generated the outputs, and prepared this manuscript draft.

## Competing interests

The author declares no competing interests.

## Acknowledgements

The author acknowledges the Copernicus Sentinel-2 programme and the providers of the Sentinel-2 Level-2A data used in this exploratory analysis.

## References

1. Copernicus Sentinel-2 Mission Performance Centre. *Optical MPC Data Quality Report – Sentinel-2 MSI L2A*. April 2026. The report documents the BOA additive offset and the Level-2A reflectance scaling convention. https://sentiwiki.copernicus.eu/
2. European Space Agency / Copernicus. *Sentinel-2 Products Specification Document*, Issue 15.1, 5 December 2025. https://sentinels.copernicus.eu/documents/d/sentinel/sentinel-2-products-specification-document-15_1
3. McFeeters, S. K. (1996). The use of the Normalized Difference Water Index (NDWI) in the delineation of open water features. *International Journal of Remote Sensing*, 17(7), 1425–1432. https://doi.org/10.1080/01431169608948714
4. Gao, B.-C. (1996). NDWI—A normalized difference water index for remote sensing of vegetation liquid water from space. *Remote Sensing of Environment*, 58(3), 257–266. https://doi.org/10.1016/S0034-4257(96)00067-3

---

## Pre-submission note

This file is a technically grounded working draft, not a submission-ready paper. Before journal submission, add the final project figures and captions, verify all table values against the archived output files, provide a precise AOI coordinate/boundary description, expand the geological literature review with relevant peer-reviewed studies on Azerbaijani mud volcanoes and Goturdag, and format the manuscript to the target journal's requirements. Do not describe the clusters as detected mudflows without independent validation.

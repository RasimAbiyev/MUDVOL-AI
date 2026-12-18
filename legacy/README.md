# Legacy scripts (superseded)

Early exploratory scripts kept for provenance only. **Do not use for results.**

| Script | Superseded by | Known issue |
|---|---|---|
| `mudvol_ai_pipeline.py` | `download_sentinel2.py` + `python -m mudvol run` | hard-coded `C:\MUDVOL-AI` path |
| `ml_analysis.py`, `process_data.py` | `mudvol/pipeline.py` | use the original nominal date 2024-08-05, not the pinned 2024-08-02 scene |
| `final_audit.py`, `final_analysis.py` | `python -m mudvol audit` | printed values only; no pass/fail checks |
| `inspect_data.py`, `validate_data.py`, `analyze_cluster_profiles.py` | `mudvol/` | ad-hoc, run from repo root only |

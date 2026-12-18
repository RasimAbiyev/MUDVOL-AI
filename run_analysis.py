"""Backward-compatible entry point (used by app.py): ``python run_analysis.py``.

The implementation lives in the ``mudvol`` package; see ``python -m mudvol --help``.
"""
from mudvol.cli import main
from mudvol.radiometry import reflectance, safe_ratio  # noqa: F401  (re-exported for tests)

if __name__ == "__main__":
    raise SystemExit(main(["run"]))

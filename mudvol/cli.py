"""Command line interface: ``python -m mudvol {run,audit}``."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .audit import audit_outputs
from .pipeline import Config, run

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="mudvol", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run the two-date spectral-change pipeline")
    r.add_argument("--raw", type=Path, default=ROOT / "data" / "raw")
    r.add_argument("--out", type=Path, default=ROOT / "outputs")
    r.add_argument("--inventory", type=Path, default=ROOT / "results" / "scene_inventory_v2.csv")
    r.add_argument("--date-a", default="20240802")
    r.add_argument("--date-b", default="20250827")
    r.add_argument("-k", "--clusters", type=int, default=3)
    r.add_argument("--seed", type=int, default=42)

    a = sub.add_parser("audit", help="check archived outputs for internal consistency")
    a.add_argument("--out", type=Path, default=ROOT / "outputs")

    args = p.parse_args(argv)
    if args.cmd == "run":
        cfg = Config(raw_dir=args.raw, out_dir=args.out, inventory=args.inventory,
                     dates={"2024": args.date_a, "2025": args.date_b},
                     n_clusters=args.clusters, random_state=args.seed)
        meta = run(cfg)
        print(f"Pipeline complete: {meta['clustered_pixels']:,} pixels clustered -> {args.out}")
        return 0
    results = audit_outputs(args.out)
    for name, ok, detail in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail and not ok else ""))
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

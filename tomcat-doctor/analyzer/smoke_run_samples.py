"""Smoke runner for sample snapshots.

Runs the analyzer logic directly (no SMTP) and prints root causes per tomcat.

Usage:
  python3 analyzer/smoke_run_samples.py
"""

from __future__ import annotations

from pathlib import Path

from correlation import load_snapshots, build_time_series
from rules.engine import evaluate_rules


def main() -> int:
    root = Path(__file__).resolve().parents[1] / "samples" / "sample-snapshots"
    out = Path(__file__).resolve().parents[1] / "analyzer" / "output"

    by = load_snapshots(root)
    if not by:
        print(f"No snapshots found under {root}")
        return 2

    print(f"Snapshots root: {root}")
    for key, snaps in sorted(by.items(), key=lambda kv: (kv[0].host_name, kv[0].tomcat_name)):
        ts = build_time_series(key, snaps)
        diag = evaluate_rules(ts)
        print(f"- {key.host_name} / {key.tomcat_name}: {diag.rootCause}")

    print(f"\nTip: run engine.py to also write diagnosis.md/json under: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

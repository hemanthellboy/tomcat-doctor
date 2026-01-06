"""Tomcat Doctor analyzer entrypoint.

Phase 1 goals:
- Read JSON snapshots from one or more Tomcat instances
- Correlate thread behavior with: CPU/GC (best-effort), request latency (if present)
- Apply explicit, explainable rules
- Produce diagnosis.json + diagnosis.md
- Send short email alert if unhealthy

No heavy dependencies required; standard library only.
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from correlation import (
    TomcatKey,
    load_snapshots,
    build_time_series,
)
from output.writers import write_diagnosis_files
from rules.engine import evaluate_rules
from alerting.emailer import maybe_send_alert


LOG = logging.getLogger("tomcat_doctor")


@dataclass(frozen=True)
class EngineConfig:
    snapshots_root: Path
    output_dir: Path

    # email
    smtp_host: Optional[str]
    smtp_port: int
    smtp_user: Optional[str]
    smtp_password: Optional[str]
    email_from: Optional[str]
    email_to: list[str]


def parse_args(argv: Optional[list[str]] = None) -> EngineConfig:
    p = argparse.ArgumentParser(prog="tomcat-doctor-analyzer")
    p.add_argument(
        "--snapshots-root",
        required=True,
        help="Root folder containing per-tomcat snapshot folders (e.g. /var/log/tomcat-doctor)",
    )
    p.add_argument(
        "--output-dir",
        required=True,
        help="Where diagnosis outputs will be written",
    )

    # Email/slack intentionally minimal. Email optional.
    p.add_argument("--smtp-host", default=None)
    p.add_argument("--smtp-port", type=int, default=587)
    p.add_argument("--smtp-user", default=None)
    p.add_argument("--smtp-password", default=None)
    p.add_argument("--email-from", default=None)
    p.add_argument("--email-to", action="append", default=[])

    a = p.parse_args(argv)

    return EngineConfig(
        snapshots_root=Path(a.snapshots_root),
        output_dir=Path(a.output_dir),
        smtp_host=a.smtp_host,
        smtp_port=a.smtp_port,
        smtp_user=a.smtp_user,
        smtp_password=a.smtp_password,
        email_from=a.email_from,
        email_to=a.email_to,
    )


def main(argv: Optional[list[str]] = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cfg = parse_args(argv)

    cfg.output_dir.mkdir(parents=True, exist_ok=True)

    LOG.info("Loading snapshots from %s", cfg.snapshots_root)

    by_tomcat = load_snapshots(cfg.snapshots_root)
    if not by_tomcat:
        LOG.warning("No snapshots found under %s", cfg.snapshots_root)
        return 2

    for key, snapshots in by_tomcat.items():
        ts = build_time_series(key, snapshots)
        diagnosis = evaluate_rules(ts)

        out_folder = cfg.output_dir / key.tomcat_name
        out_folder.mkdir(parents=True, exist_ok=True)
        write_diagnosis_files(out_folder, diagnosis)

        maybe_send_alert(
            diagnosis=diagnosis,
            smtp_host=cfg.smtp_host,
            smtp_port=cfg.smtp_port,
            smtp_user=cfg.smtp_user,
            smtp_password=cfg.smtp_password,
            email_from=cfg.email_from,
            email_to=cfg.email_to,
        )

    LOG.info("Done. Output written to %s", cfg.output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

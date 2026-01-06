"""Diagnosis output writers.

Outputs per tomcat:
- diagnosis.json
- diagnosis.md
"""

from __future__ import annotations

import json
from pathlib import Path

from rules.engine import Diagnosis


def write_diagnosis_files(out_dir: Path, diagnosis: Diagnosis) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    # diagnosis.json
    json_path = out_dir / "diagnosis.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "schemaVersion": diagnosis.schemaVersion,
                "host": diagnosis.host,
                "tomcat": diagnosis.tomcat,
                "timestamp": diagnosis.timestamp,
                "rootCause": diagnosis.rootCause,
                "evidence": diagnosis.evidence,
                "recommendedActions": diagnosis.recommendedActions,
                "unhealthy": diagnosis.unhealthy,
                "ruleEvaluations": diagnosis.ruleEvaluations,
            },
            f,
            indent=2,
            sort_keys=False,
        )

    # diagnosis.md
    md_path = out_dir / "diagnosis.md"
    with md_path.open("w", encoding="utf-8") as f:
        f.write(f"TOMCAT: {diagnosis.tomcat}\n")
        f.write(f"HOST: {diagnosis.host}\n\n")

        f.write("ROOT CAUSE:\n")
        f.write(f"{diagnosis.rootCause}\n\n")

        f.write("EVIDENCE:\n")
        for e in diagnosis.evidence:
            f.write(f"- {e}\n")
        f.write("\n")

        f.write("RECOMMENDED ACTIONS:\n")
        for a in diagnosis.recommendedActions:
            f.write(f"- {a}\n")
        f.write("\n")

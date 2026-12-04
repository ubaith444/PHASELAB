"""JSON, CSV, and Markdown report generation for Phase 1.3.8 evaluation."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def write_evaluation_reports(
    metrics: dict[str, Any],
    json_path: Path,
    csv_path: Path,
    md_path: Path,
) -> None:
    """Write machine-readable JSON/CSV and human-readable Markdown evaluation reports."""
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["metric", "value"])
        for k, v in metrics.items():
            writer.writerow([k, v])

    md_lines = [
        "# PHASELAB — Phase 1.3.8: Ground-Truth Evaluation Report",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
    ]
    for k, v in metrics.items():
        md_lines.append(f"| `{k}` | `{v}` |")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

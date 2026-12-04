"""Phase 7.6: Video and Football Data Integrations (CSV/JSON import + deduplication)."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass


@dataclass
class ImportResult:
    imported_count: int
    duplicate_count: int
    records: list[dict]


def import_fixtures_csv(csv_text: str, source_provider: str = "csv_upload") -> ImportResult:
    """Parse and deduplicate fixture CSV records with source attribution."""
    reader = csv.DictReader(io.StringIO(csv_text))
    seen: set[tuple[str, str, str]] = set()
    records: list[dict] = []
    dups = 0
    for row in reader:
        key = (row.get("match_date", ""), row.get("home_team", ""), row.get("away_team", ""))
        if key in seen:
            dups += 1
            continue
        seen.add(key)
        records.append({**row, "source_provider": source_provider})
    return ImportResult(imported_count=len(records), duplicate_count=dups, records=records)

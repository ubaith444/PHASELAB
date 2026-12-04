# PHASELAB — Chennaiyin FC Football Ball Detection Dataset

- **Club:** Chennaiyin FC
- **Competition:** Indian Super League (ISL)
- **Seasons:** 2014–15 through 2026–27
- **Class:** `football` (`class_id = 0`)

## Directory Structure
- `raw/chennaiyin_fc/` — Original licensed Chennaiyin FC ISL match videos organized by season (e.g., `raw/chennaiyin_fc/2023-24/`).
- `manifests/` — Video provenance, licensing, and versioned readiness manifests (`videos.jsonl`, `dataset_versions.json`, `chennaiyin_match_inventory.yaml`).
- `extracted_frames/` — Reproducibly extracted frames with source frame indices and timestamps.
- `annotations/` — Manually verified `BallFrameAnnotation` JSONL records.
- `evaluation/` — Dataset statistics and validation reports.

## Dataset Readiness Validation (Phase 1.3.0)
Run the automated readiness validator before any frame extraction, annotation, or training:

```bash
python scripts/validate_dataset_readiness.py
```

This scans `datasets/` recursively, probes video streams with `ffprobe`, computes SHA-256 checksums, flags duplicates and unverified licenses, and updates `manifests/videos.jsonl` and `manifests/dataset_versions.json`. Exit code `0` indicates `READY`; exit code `2` indicates `BLOCKED`.

## Compliance & Provenance
- User-provided videos proceed through technical validation (FFprobe readability, SHA-256, deduplication) without a mandatory licensing execution gate.
- Provenance and rights metadata (`source`, `licence`, `usage_permission`) are preserved when provided and explicitly recorded as `unverified` or `unknown` when missing—never fabricated.

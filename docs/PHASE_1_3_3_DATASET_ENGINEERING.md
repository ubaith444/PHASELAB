# PHASELAB — Phase 1.3.3: Dataset Engineering & Validation

**Status:** Infrastructure Implemented & Unit-Tested (Real-match footage & manual annotations pending)  
**Dataset Version:** `1.0.0`

## Implemented Components
- `python/src/phaselab/datasets/ball_detection/ingestor.py`: `ingest_football_video` and `compute_sha256` for immutable raw video ingestion, SHA-256 verification, resolution/FPS/duration extraction, and source/license provenance.
- `python/src/phaselab/datasets/ball_detection/pipeline.py`: `save_annotations_jsonl`, `load_annotations_jsonl`, `export_yolo_data_yaml`, and `run_dataset_audit` for deterministic annotation persistence, YOLO `data.yaml` export, and versioned QA + match-separated split auditing.

## Limitations
- `datasets/ball_detection/` does not yet contain licensed real-match football videos or manual annotations; therefore, dataset validation against real match data has not been executed.

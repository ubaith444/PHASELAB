# PHASELAB — Phase 1.3.1: Football Ball Detection Dataset Preparation

**Status:** Infrastructure Implemented & Verified (awaiting licensed real-match footage ingestion)  
**Dataset Version:** `1.0.0`  
**Class:** `football` (`class_id = 0`)

## 1. Architecture & Organization

All Phase 1.3.1 components are implemented under `phaselab.datasets.ball_detection` and integrated with existing `phaselab.datasets.manifest` and `phaselab.datasets.evaluation`:

- `configs/ball_detection_dataset.yaml` — Dataset versioning, paths, extraction, and split configuration.
- `datasets/ball_detection/` — Organized directory structure:
  - `raw/` — Original licensed match videos (preserved read-only).
  - `frames/` — Reproducibly extracted frames.
  - `annotations/` — Structured `BallFrameAnnotation` JSON/JSONL records.
  - `labels/` — Normalized YOLO `.txt` label files.
  - `metadata/` — Extraction manifests and video metadata.
  - `splits/` — Match-separated split manifests (`TRAIN` 70%, `VAL` 15%, `TEST` 15%).
  - `reports/` — Dataset QA validation reports.

## 2. Modules

1. **Schema (`python/src/phaselab/datasets/ball_detection/schema.py`)**
   - Single class: `football` (`BALL_CLASS_ID = 0`).
   - `NormalizedYOLOBBox`: Tight normalized `[0, 1]` bounding boxes with `to_yolo_line()`, `from_yolo_line()`, `from_xyxy()`, and `iou()`.
   - `BallBoxAnnotation`: Records `visibility`, `occlusion`, `motion_blur`, `ball_scale`, and `annotation_quality`. Enforces that `invisible` or `uncertain` balls cannot have invented bounding boxes.
   - `BallFrameAnnotation`: Supports `positive`, `negative`, and `ignore` frames.

2. **Frame Extraction (`python/src/phaselab/datasets/ball_detection/frame_extractor.py`)**
   - `extract_frames_from_video`: Reproducible temporal sampling, event-based extraction, and difficult-frame extraction while preserving `frame_index` and `timestamp_sec`.

3. **Dataset Splitting (`python/src/phaselab/datasets/ball_detection/splitter.py`)**
   - `create_match_separated_splits`: Reuses `phaselab.datasets.evaluation.generate_match_splits` and `check_match_leakage` to enforce strict match-level separation (70/15/15).

4. **Quality Assurance (`python/src/phaselab/datasets/ball_detection/qa.py`)**
   - `validate_ball_dataset`: Checks duplicate `frame_id`s, image/label file correspondence, YOLO coordinate bounds, class IDs, and duplicate boxes; generates `BallDatasetValidationReport` (JSON & Markdown).
   - `compare_annotations_for_review` & `resolve_disagreement`: Supports independent annotation review and disagreement resolution.

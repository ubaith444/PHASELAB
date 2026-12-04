# PHASELAB — Phase 1.2 Technical Report: Player Detection

## 1. Executive Summary
Phase 1.2 implements a modular, Python-first, CPU-compatible YOLO11n person/player-candidate detection pipeline integrated with Phase 1.1 (`FramePreprocessor` and `SpatialTransform`). All software components, schemas, provenance tracking, evaluation metrics, visualization, and CPU benchmarks are implemented and functionally tested. Ground-truth accuracy on real football footage remains unverified pending labelled match data.

## 2. Task Status Matrix

| Task | Description | Status |
|---|---|---|
| 1 | Annotation & taxonomy guidelines | **FUNCTIONALLY TESTED** (`docs/DETECTION_TAXONOMY.md`, `taxonomy.py`) |
| 2 | Match-separated evaluation dataset | **IMPLEMENTED** (schema/leakage checks in `ground_truth.py`; no real dataset on disk) |
| 3 | YOLO11 dependencies & licensing | **FUNCTIONALLY TESTED** (`ultralytics 8.4.226`, `torch 2.15.0+cpu`, AGPL-3.0/Commercial noted) |
| 4 | Worker-scoped model loading | **FUNCTIONALLY TESTED** (`ModelLoader` singleton + SHA-256 verification) |
| 5 | Single-frame YOLO11n CPU inference | **FUNCTIONALLY TESTED** (`PlayerDetector` + CPU integration test) |
| 6 | Video-frame pipeline integration | **FUNCTIONALLY TESTED** (`FramePreprocessor.process` -> `PlayerDetector.detect_frame`) |
| 7 | Coordinate restoration & validation | **FUNCTIONALLY TESTED** (`SpatialTransform.inverse_box` + `BoundingBox` invariants) |
| 8 | Typed contracts & provenance | **FUNCTIONALLY TESTED** (`DetectionObservation` v1.0.0, `FrameDetections`, `ModelProvenance`) |
| 9 | Visual inspection overlay | **FUNCTIONALLY TESTED** (`draw_detections` in `visualize.py`) |
| 10 | Ground-truth evaluation | **FUNCTIONALLY TESTED** (pipeline tested on synthetic GT; real GT **NOT STARTED**) |
| 11 | Model & resolution experiments | **IMPLEMENTED** (`run_detection_experiments.py`; **NOT RUN** pending labelled data) |
| 12 | CPU performance benchmarking | **BENCHMARKED** (`4.30 FPS`, `232.15 ms` mean total, `98.3%` inference) |
| 13 | Rust optimization evaluation | **BENCHMARKED** (NumPy `< 0.08 ms/frame`; Rust not justified) |
| 14 | Phase 1.2 technical report | **IMPLEMENTED** (this document) |

## 3. Recommendations
1. Ingest a manually reviewed, match-split-isolated football dataset into `datasets/` and execute `scripts/run_detection_experiments.py`.
2. For higher CPU throughput (>4.3 FPS), benchmark ONNX Runtime / OpenVINO export before considering GPU or Rust changes.

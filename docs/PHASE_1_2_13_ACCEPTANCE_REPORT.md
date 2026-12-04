# PHASELAB — Phase 1.2.13 Acceptance Report

**Final Decision:** **CONDITIONALLY ACCEPTED**

## 1. Acceptance Criteria Status

| # | Criterion | Status | Notes |
|---|---|---|---|
| 1 | Detection (YOLO11n CPU, load once/worker, reproducible config) | **PASS** | `ModelLoader`, `PlayerDetector`, `39` tests passing |
| 2 | Coordinates (`xyxy` original-frame pixels, inverse letterbox) | **PASS** | `SpatialTransform.inverse_box` verified |
| 3 | Records (timestamps, frame_index, conf, class, bbox, IDs, provenance) | **PASS** | `DetectionObservation` v1.0.0, `class_name="person"` |
| 4 | Dataset (manually labelled football frames, match-separated splits) | **NOT VERIFIED** | `datasets/` contains templates only |
| 5 | Evaluation (P/R/F1/mAP50/mAP50-95/AP_small vs real GT) | **NOT VERIFIED** | No real labelled dataset available |
| 6 | Robustness (distant, crowded, occlusion, blur, lighting, angles) | **NOT VERIFIED** | No real footage evaluated |
| 7 | Performance (cold/warm latency, FPS, CPU, RAM) | **PASS** | `4.30 FPS`, `232.152 ms` mean total, `399.3 MB` RSS |
| 8 | Testing (unit, integration, regression, evaluation, failure cases) | **PASS** | `39 passed in 9.23s` |
| 9 | Reproducibility (weights hash, config, versions, git commit, run_id) | **PASS** | `ModelProvenance` + `DetectionModelProvenance` |
| 10 | Rust (adopted only when benchmarks justify over Python/NumPy) | **PASS** | NumPy `< 0.08 ms/frame`; Rust not added |
| 11 | Documentation (setup, methodology, limitations, benchmarks) | **PASS** | All Phase 1.2 docs present |

## 2. Confirmed Defects & Limitations
1. **Ground-truth dataset unavailable**: `datasets/` contains templates only; football-specific P/R/F1/mAP are **NOT VERIFIED**.
2. **YOLO11s and YOLO11m unavailable**: Weights are not present locally; `yolo11n` remains the baseline and model comparison is **PENDING**.
3. **Generic COCO `person` classification**: Pretrained `person` does not distinguish players, goalkeepers, referees, or assistant referees; `class_name="person"` is preserved.

## 3. Prioritized Remediation List
1. **[P0]** Ingest a manually reviewed, match-split-isolated football dataset into `datasets/annotations/` and `datasets/raw/`, then run `generate_evaluation_report`.
2. **[P1]** Place `yolo11s.pt` and `yolo11m.pt` in `models/pretrained/` (subject to licensing review) and run `scripts/run_detection_experiments.py`.
3. **[P2]** Defer role classification (player/goalkeeper/referee) to a dedicated downstream classifier.

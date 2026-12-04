# PHASELAB Evaluation Methodology

## 1. Evaluation Methodology

| Component | Metrics | Definition & Calculation |
|---|---|---|
| **Object Detection** (Player, Ball) | Precision, Recall, mAP50, mAP50-95 | IoU-based matching against ground-truth bounding boxes (COCO-style thresholds). |
| **Multi-Object Tracking** | HOTA, IDF1, MOTA, ID Switches | Higher Order Tracking Accuracy, ID F1 score, Multiple Object Tracking Accuracy, and identity switch count. |
| **Ball Tracking** | Detection Recall, Localization Error | Recall at distance threshold; Euclidean pixel/metre error vs. ground-truth ball centre. |
| **Team Classification** | Accuracy, Precision, Recall, F1 | Per-track/per-frame team label agreement against annotated team IDs. |
| **Player Identity Association** | Top-1 / Top-5 Accuracy, IDF1 | Correct player ID assignment across occlusions and camera cuts. |
| **Pitch Calibration** | Reprojection Error | Mean pixel distance between projected pitch keypoints and annotated ground truth. |
| **Coordinate Mapping** | Position Error (metres) | Euclidean distance between mapped 2D pitch coordinates and ground-truth world coordinates. |
| **3D Reconstruction** | MPJPE, Reconstruction Error | Mean Per Joint Position Error (mm) against 3D ground truth. |
| **Performance** | FPS, Latency (ms/frame), CPU/RAM/VRAM | End-to-end throughput and resource utilization on target hardware. |

## 2. Available Test Results
- **Unit Tests (Phase 0.2 & 0.3)**:
  - `pytest python/tests -v`: 13 passed (configuration loading, validation, env overrides, secret handling, package imports).
  - `cargo test` (`rust/phaselab_core`): 4 passed.

## 3. Ground-Truth Validation Status
- **Not started**: No computer vision or ML models have been validated against ground-truth football datasets yet.

## 4. Hardware Benchmarks
- **Not started**: No inference or video-processing benchmarks have been run yet.

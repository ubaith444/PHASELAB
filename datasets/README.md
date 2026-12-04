# PHASELAB — Football Ground-Truth Dataset Preparation

## Directory Structure
- `datasets/raw/` — Legally cleared football footage or extracted frames.
- `datasets/annotations/` — Manually reviewed `GroundTruthDataset` JSON files.
- `datasets/manifests/` — Match-level dataset manifests (`dataset_manifest.template.json`).
- `datasets/splits/` — Match-level train/val/test split definitions (`match_splits.template.yaml`).

## Required `GroundTruthDataset` JSON Format
Validated by `phaselab.models.detection.ground_truth.load_ground_truth_json`:
- `dataset_id` (str), `annotation_version` (str, e.g. `"1.0.0"`), `annotations` (list of `GroundTruthAnnotation`):
  - `frame_index` (`int >= 0`), `frame_width` (`int > 0`), `frame_height` (`int > 0`)
  - `class_id`: `0`, `class_name`: `"person"` (Phase 1.2 detects all visible people; role classification is deferred)
  - `bbox`: `{ "x1": float, "y1": float, "x2": float, "y2": float }` in original-frame pixels (`x2 > x1`, `y2 > y1`, within frame bounds)
  - `match_id` (str, non-empty), `split` (`"train" | "val" | "test"`), `is_manual_review`: `true`
  - `condition` (optional `CameraCondition`): `wide_angle`, `distant_small`, `crowded`, `occlusion`, `motion_blur`, `difficult_lighting`, `close_up`, `camera_angle`

## Annotation Guidelines
- **Scope**: Annotate all visible players, goalkeepers, referees, and assistant referees as `person` (`class_id=0`).
- **Occlusion & Truncation**: Draw tight `xyxy` boxes around the visible body extent.
- **Ambiguous Objects**: Omit or mark unlabelled if height `< 10 px` and unrecognizable as a person.
- **Split Isolation**: Every `match_id` must belong to a single split (`train`, `val`, or `test`); `GroundTruthDataset` rejects cross-split match leakage.

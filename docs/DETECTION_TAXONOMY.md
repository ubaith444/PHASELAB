# PHASELAB — Detection Scope & Class Taxonomy (Phase 1.2.3)

## 1. Detection Scope
- **Active Class (`class_id = 0`, `class_name = "person"`)**: Detects all visible people in the frame (football players, goalkeepers, referees, assistant referees, and any visible sideline staff/spectators).
- **Excluded (`class_id = 32`, `ball`)**: Explicitly excluded from Phase 1.2; handled independently in **Phase 1.3**.
- **Role Distinction Policy**: A pretrained COCO `person` detector **cannot** distinguish players, goalkeepers, referees, coaches, or spectators. Role classification is deferred to downstream modules (team/role classification & Re-ID); Phase 1.2 emits `class_name="person"` only.

## 2. Stable Class Definitions & Schema Alignment
Defined in `phaselab.models.detection.taxonomy`:
- `DetectionClassId.PERSON = 0` / `DetectionClassName.PERSON = "person"`
- `PlayerDetection` enforces `validate_detection_class(class_id, class_name)` and keeps `track_id=None`, `player_id=None`.
- `VisibilityState`: `visible`, `partially_occluded`, `heavily_occluded`, `unknown` (default `unknown` for model predictions; populated for ground-truth annotations).

## 3. Annotation & Ambiguous-Object Conventions
- **Bounding Boxes**: Tight axis-aligned `xyxy` pixel coordinates around the visible body (including outstretched limbs, excluding equipment/shadows).
- **Occlusion**: Annotate visible extent; mark `partially_occluded` (<50% occluded) or `heavily_occluded` (>=50% occluded).
- **Ambiguous / Unlabelled**: Objects too small/blurred to confirm as a person (<10 px height) are omitted or marked `unknown`; never fabricated as `player`.

## 4. Extensibility & Licensing
- **Future Extension**: New classes (e.g., `ball` in Phase 1.3 or fine-grained roles) are added as new `DetectionClassId` entries without altering `PERSON = 0`, preserving backward compatibility for stored `FrameDetections` records.
- **Licensing**: `ultralytics` YOLO11n weights are dual-licensed (AGPL-3.0 / Commercial); football datasets must be cleared for intended research/commercial use in `docs/DATASET_LICENSES.md`.

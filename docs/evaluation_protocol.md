# PHASELAB Evaluation Protocol & Dataset Splitting (M5)

## 1. Task-Specific Evaluation Datasets
Four separate evaluation datasets are defined in `phaselab.datasets.evaluation.TASK_DATASET_IDS`:
1. `phaselab_eval_player_detection` (`PLAYER_DETECTION`)
2. `phaselab_eval_ball_detection` (`BALL_DETECTION`)
3. `phaselab_eval_player_tracking` (`PLAYER_TRACKING`)
4. `phaselab_eval_team_classification` (`TEAM_CLASSIFICATION`)

## 2. Match-Level Splitting & Leakage Prevention
- **Split unit**: `match_id` (never individual frames or clips).
- **Multi-camera rule**: All cameras, edited clips, and derived frames from a single `match_id` must belong to the same split (`TRAIN`, `VAL`, or `TEST`).
- **Determinism**: `generate_match_splits()` uses SHA-256 hashing of `(seed, match_id)` for reproducible assignments.
- **Test-set lock**: Approved test matches are recorded in `locked_test_matches` and pinned to `SplitType.TEST`.
- **Leakage check**: `check_match_leakage()` and `EvaluationDatasetManifest.validate_qc()` fail if any `match_id` appears in more than one split.

## 3. Immutability & Provenance
- Every `EvaluationEntryRecord` records `source_video_sha256`, `annotation_version`, `annotation_sha256`, `schema_version`, `included`, and `created_at`.
- `EvaluationDatasetManifest.save_json(..., overwrite=False)` refuses to overwrite existing evaluation versions.

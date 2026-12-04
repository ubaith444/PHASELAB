# PHASELAB — Phase 1.3.V.1: Chennaiyin FC Dataset Preparation

**Status:** Infrastructure Implemented & Unit-Tested (Licensed ISL footage acquisition pending)

## Implemented Workflow
1. **License & Duplicate Guards (`phaselab.datasets.ball_detection.chennaiyin`):**
   - `ChennaiyinMatchRecord` & `ChennaiyinIngestedVideo` capture match ID, season, date, opponent, home/away, camera type, source URL, copyright owner, license, permission status, ML-training permission, SHA-256, resolution, FPS, duration, and codec.
   - `ingest_chennaiyin_video` rejects any video where `permission_status != "authorized"` or `ml_training_permitted` is `False`, and rejects duplicate files by SHA-256.
2. **Frame Extraction & Annotation:**
   - Uses `extract_frames_from_video` for reproducible frame extraction and `BallFrameAnnotation` for manual bounding-box annotation (`visible`, `partially_occluded`, `unknown`, and `negative`/`ignore` frames).
3. **Match-Separated Splitting:**
   - Uses `create_match_separated_splits` to enforce strict match-level `TRAIN`/`VAL`/`TEST` separation.

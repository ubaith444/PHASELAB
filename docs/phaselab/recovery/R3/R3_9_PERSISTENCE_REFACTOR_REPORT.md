# R3.9 Persistence Refactor Report

- `POST /api/v1/processing-jobs` now persists `ProcessingJobORM` rows to PostgreSQL (`processing_jobs` table), aligning API state with `worker.py`.
- `POST /api/v1/videos/upload` persists `IngestedVideoORM` rows to PostgreSQL (`ingested_videos` table).

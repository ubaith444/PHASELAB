# R6 Video Workflow Report
- `POST /api/v1/videos/upload` enforces streaming size limit (`413`), container magic bytes (`415`), path traversal guard, and SHA-256 deduplication (`409`).
- `RedisJobQueue` + `run_worker_loop` persist `ProcessingJobORM` to PostgreSQL (`COMPLETED 100.0%`).

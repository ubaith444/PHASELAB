# R3.4 Job Persistence Report

- Added `ProcessingJobORM` (`processing_jobs` table) to `python/src/phaselab/database/models.py`.
- Added `_persist_job_to_db()` in `python/src/phaselab/delivery/worker.py` to upsert job state, progress, attempts, and error details into PostgreSQL.

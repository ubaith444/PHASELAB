# R3.3 Queue Reliability Report
- **Exactly-once job creation:** Enforced by PostgreSQL `UNIQUE` constraint on `processing_jobs.idempotency_key` + `IntegrityError` handler.
- **At-least-once queue delivery:** `RedisJobQueue` (`rpush`/`lpop`) + `ProcessingWorker` (`active_locks`, `max_attempts`, `dead_letter_queue`).

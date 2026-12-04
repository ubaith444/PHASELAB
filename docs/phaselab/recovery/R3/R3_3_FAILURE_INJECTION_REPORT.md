# R3.3 Failure Injection Report
- **DB Commit Succeeds + Redis Dispatch Fails:** `ProcessingJobORM` remains `QUEUED` in PostgreSQL; requires a `QUEUED`-row reconciler or transactional outbox to re-enqueue.
- **Worker Retry & DLQ:** Verified in R3.2 (`max_attempts=2` -> `FAILED` + `dead_letter_queue`).

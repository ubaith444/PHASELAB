# R3.4 Queue Reliability Report

- `RedisJobQueue` + `ProcessingWorker` + `_persist_job_to_db()` provide at-least-once delivery with bounded `max_attempts` retries and `dead_letter_queue`.

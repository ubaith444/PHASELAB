# R3.2 Job Reliability Report

- `InMemoryJobQueue` is used by default in isolated unit tests; `RedisJobQueue` is activated when `PHASELAB_REDIS_URL` is configured.
- `ProcessingWorker` enforces `active_locks`, `max_attempts`, `dead_letter_queue`, and `cancel_requested`.

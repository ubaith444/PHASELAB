# R3.3 Job Lifecycle Report

- `run_worker_loop` dequeues `job_id` from `RedisJobQueue`, initializes `JobRecord` if not in memory, and runs `ProcessingWorker.process_next()` (`VALIDATING` -> `PROCESSING` -> `RENDERING` -> `EXPORTING` -> `COMPLETED`, or retry/`FAILED` + `dead_letter_queue`).

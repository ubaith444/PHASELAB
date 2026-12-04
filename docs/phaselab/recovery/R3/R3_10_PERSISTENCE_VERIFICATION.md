# R3.10 Persistence Verification

- `MatchORM`, `IngestedVideoORM`, and `ProcessingJobORM` persist to PostgreSQL (`localhost:5432`).
- `RedisJobQueue` + `run_worker_loop` persist job state to PostgreSQL across restarts.

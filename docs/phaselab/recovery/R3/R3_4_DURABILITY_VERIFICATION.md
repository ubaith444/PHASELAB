# R3.4 Durability Verification

- **PostgreSQL (`localhost:5432`):** Fresh `Session(eng)` query `s.get(ProcessingJobORM, 'job_r34_pg')` returned:
  `pg_job: job_r34_pg COMPLETED 100.0` (Exit 0).
- **Redis (`localhost:6379`):** `RedisJobQueue` enqueued and `run_worker_loop` dequeued and persisted state to PostgreSQL.

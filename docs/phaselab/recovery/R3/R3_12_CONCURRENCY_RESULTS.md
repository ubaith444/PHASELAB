# R3.12 Concurrency Results

- `submit_job` checks `ProcessingJobORM.idempotency_key` in PostgreSQL before inserting (`IMPLEMENTED`, `FUNCTIONALLY_TESTED`).
- `ProcessingJobORM.idempotency_key` has a `UNIQUE` constraint in PostgreSQL (`VALIDATED`).

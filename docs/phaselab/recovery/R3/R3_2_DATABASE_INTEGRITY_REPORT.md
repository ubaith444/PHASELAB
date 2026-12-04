# R3.2 Database Integrity Report
- `ProcessingJobORM.idempotency_key` has a PostgreSQL `UNIQUE` constraint (`processing_jobs_idempotency_key_key`).
- `IntegrityError` is caught and resolved to the winning row.

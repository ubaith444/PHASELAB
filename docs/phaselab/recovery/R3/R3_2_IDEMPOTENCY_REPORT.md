# R3.2 Idempotency Report
- `submit_job` checks `idempotency_index` + PostgreSQL `ProcessingJobORM.idempotency_key` and catches `sqlalchemy.exc.IntegrityError` on concurrent `INSERT` races, returning the winning `JobResponse` without duplicate enqueuing.

# R3.3 Transaction Integrity Report
- `submit_job` opens a fresh `Session(db_engine)` on `IntegrityError` to fetch the winning `ProcessingJobORM` row, avoiding invalid transaction reuse.

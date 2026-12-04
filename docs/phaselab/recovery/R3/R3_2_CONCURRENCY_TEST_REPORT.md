# R3.2 Concurrency Test Report
- **10-Thread Concurrent Test:** `ThreadPoolExecutor(max_workers=10)` firing 10 simultaneous `POST /api/v1/processing-jobs` with the same `idempotency_key` against PostgreSQL.
- **Result:** `codes_all_202: True`, `unique_job_ids: 1` (Exit 0).

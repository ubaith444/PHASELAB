# R3.2 Failure Register
- **Note:** `idempotency_key` is globally unique in `processing_jobs` rather than composite `(org_id, idempotency_key)`; a future migration can scope it per-org if needed.

# R3.3 Idempotency Scope Report
- `idempotency_key` is currently globally unique on `processing_jobs`; scoping to `(org_id, idempotency_key)` and rejecting payload mismatches (`409`) are recommended future enhancements.

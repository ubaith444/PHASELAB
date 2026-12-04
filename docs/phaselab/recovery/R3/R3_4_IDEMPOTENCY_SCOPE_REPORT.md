# R3.4 Idempotency Scope Report
- Idempotency is scoped to `(org_id, idempotency_key)` via `uq_job_org_idempotency`.
- Verified `org_a` and `org_b` can submit the same `idempotency_key` independently (`cross_org_ok: True`).

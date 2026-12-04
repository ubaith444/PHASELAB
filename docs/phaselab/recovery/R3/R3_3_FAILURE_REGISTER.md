# R3.3 Failure Register (Updated R3.4)
- **Resolved:** Transactional outbox (`outbox_events`) + `dispatch_pending_outbox()` added.
- **Resolved:** Idempotency scoped to `(org_id, idempotency_key)` via `uq_job_org_idempotency`.

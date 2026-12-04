# R3.4 Implementation Report (Durable Queue Dispatch & Tenant-Scoped Idempotency)
- Added `OutboxEventORM` (`outbox_events`) and `ProcessingJobORM.org_id` + `UniqueConstraint("org_id", "idempotency_key")` in `database/models.py`.
- Applied Alembic migration `771d71d286d2_r3_4_outbox_tenant_idempotency.py`.
- Wired atomic job + outbox persistence in `delivery/api.py` and `dispatch_pending_outbox()` (`FOR UPDATE SKIP LOCKED`) in `delivery/worker.py`.

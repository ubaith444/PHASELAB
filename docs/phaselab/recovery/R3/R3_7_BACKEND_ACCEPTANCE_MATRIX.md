# R3.7 Backend Acceptance Matrix

| Requirement | Status |
|---|---|
| Outbox Delivery (`OutboxEventORM` + `dispatch_pending_outbox`) | `VALIDATED` |
| Tenant-Scoped Idempotency (`uq_job_org_idempotency`) | `VALIDATED` |
| Auth & RBAC (`ADMIN` / `ANALYST` / `VIEWER`) | `VALIDATED` |
| Alembic Migrations (`771d71d286d2`) | `VALIDATED` |
| Backend Regression (`pytest` 24/24) | `VALIDATED` |
| Tactical / CV / ML / LLM Pipelines | `NOT_STARTED` / `BLOCKED` |

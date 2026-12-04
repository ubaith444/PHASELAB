# R3.5 Tenant Isolation Report
- `ProcessingJobORM` enforces `UniqueConstraint("org_id", "idempotency_key", name="uq_job_org_idempotency")`.
- `org_id` defaults to `"org_default"` with `server_default="org_default"` for existing rows.

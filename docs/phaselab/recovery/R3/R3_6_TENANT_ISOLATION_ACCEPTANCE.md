# R3.6 Tenant Isolation Acceptance
- **Classification:** `VALIDATED`
- `uq_job_org_idempotency` (`org_id`, `idempotency_key`) allows independent keys per organization (`cross_org_ok: True`).
- Cross-tenant resource access returns `403 Forbidden` (`test_phase51_security.py`).

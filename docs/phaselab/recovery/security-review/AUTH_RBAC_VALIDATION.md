# Auth & RBAC Validation
- Unauthenticated requests return `401 Unauthorized`.
- `VIEWER` write requests and `ANALYST` admin requests return `403 Forbidden`.
- Cross-tenant access returns `403 Forbidden` (`test_phase51_security.py`).

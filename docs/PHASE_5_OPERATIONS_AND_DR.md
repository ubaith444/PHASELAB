# PHASELAB — Phase 5: Operations, Disaster Recovery & Licensing Register

## 1. Observability & Health Checks (5.5)
- **Health**: `GET /health` (`200 OK`)
- **Readiness**: `GET /ready` (reports `queue_depth`)
- **Correlation**: `X-Correlation-ID` propagated on every HTTP response.
- **Security Audit**: `app.state.audit` (`SecurityAuditLog`) records RBAC denials, cross-tenant IDOR attempts, and token revocations.

## 2. Backup, Disaster Recovery & RPO/RTO (5.6)
- **Proposed RPO**: `<= 15 minutes` (via PostgreSQL WAL archiving + S3-compatible object versioning).
- **Proposed RTO**: `<= 30 minutes` (via `docker-compose` + `alembic upgrade head` + object-storage restore).
- **Migration Safety**: Use expand-and-contract migrations; never drop columns in-place without a deprecation release.

## 3. Licensing Register (5.7)
| Component | License | Permitted Usage | Restrictions | Status |
| :--- | :--- | :--- | :--- | :--- |
| Python / FastAPI / Pydantic / PyArrow | MIT / BSD / Apache-2.0 | Commercial & Research | Attribution | APPROVED |
| OpenCV / NumPy / PyTorch | Apache-2.0 / BSD-3 | Commercial & Research | Attribution | APPROVED |
| `yolo11n.pt` (Ultralytics) | AGPL-3.0 | Research / AGPL-compliant | Commercial use requires Ultralytics Enterprise license | CONDITIONAL |
| Match Video Footage | Proprietary / Rights-holder | Internal R&D only | No redistribution | RESTRICTED |

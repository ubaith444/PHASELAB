# 05. Frontend Dependency Matrix (F0 Audit)

| Frontend Module | Backend Dependency | Readiness | Blockers & Evidence | Required Backend Changes |
|---|---|---|---|---|
| **Dashboard** | Summary & system-status APIs | **BLOCKED** | Only `/health` and `/ready` exist; no `/api/v1/dashboard/summary` or DB-backed counts. | Add `/api/v1/dashboard/summary` backed by PostgreSQL. |
| **Authentication** | Login, session & RBAC APIs | **BLOCKED** | Only `/api/v1/auth/revoke` exists; no `/login`, `/refresh`, `/me`, or user DB table. | Implement User ORM, `/login`, `/refresh`, `/me`, and `CORSMiddleware`. |
| **Matches** | Match CRUD & metadata APIs | **BLOCKED** | `MatchORM` exists in `database/models.py`, but 0 Match endpoints exist in `api.py`. | Implement `/api/v1/matches` CRUD router. |
| **Video processing** | Upload, jobs & worker APIs | **PARTIAL** | `POST /api/v1/videos` (JSON only) & `/processing-jobs` exist, but are in-memory; no multipart upload; `Dockerfile.worker` is a no-op. | Add multipart upload, persist jobs to PostgreSQL/Redis, run real worker. |
| **Video analysis** | Video & annotation artifacts | **PARTIAL** | `/artifacts/{id}` and `/download` exist, but in-memory; no Range streaming or annotation query API. | Persist artifacts, add HTTP Range streaming & annotation endpoints. |
| **Player intelligence** | Validated player & tracking outputs | **BLOCKED** | No Player or Tracking API endpoints in `api.py`; `tracking/bytetrack.py` not wired to API. | Expose player & tracking query endpoints from persisted outputs. |
| **Team intelligence** | Team classification & statistics | **BLOCKED** | No Team API endpoints in `api.py`. | Expose team classification & stats endpoints. |
| **Tactical intelligence** | Validated spatial & event data | **BLOCKED** | No Tactical/Spatial API endpoints in `api.py`. | Expose spatial/tactical endpoints after pipeline persistence. |
| **Reports** | Report generation & retrieval | **BLOCKED** | No Report API endpoints in `api.py`. | Implement `/api/v1/reports` endpoints. |
| **AI assistant** | Supported AI query & evidence APIs | **BLOCKED** | No AI Assistant API endpoints in `api.py`. | Implement `/api/v1/assistant/query` endpoint. |
| **Administration** | User, role & configuration APIs | **BLOCKED** | No User/Org/Admin API endpoints in `api.py`. | Implement `/api/v1/admin/*` endpoints with `ADMIN` RBAC. |

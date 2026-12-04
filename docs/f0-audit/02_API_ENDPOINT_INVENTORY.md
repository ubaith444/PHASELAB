# 02. API Endpoint Inventory (F0 Audit)

**Source Inspected:** `python/src/phaselab/delivery/api.py` (207 lines)  
**Entrypoint:** `apps/api/main.py` -> `create_app()`  
**Total Verified Endpoints:** **12**

| # | Method | Path | Auth | RBAC | Request Schema | Response Schema | Status Code(s) | Implementation Status |
|---|---|---|---|---|---|---|---|---|
| 1 | `GET` | `/health` | None | Public | — | `{"status": "ok"}` | `200` | Implemented (static) |
| 2 | `GET` | `/ready` | None | Public | — | `{"status": "ready", "queue_depth": int}` | `200` | Implemented (in-memory queue only; does not check DB/Redis) |
| 3 | `POST` | `/api/v1/auth/revoke` | Bearer JWT | Any authenticated (`ADMIN`, `ANALYST`, `VIEWER`) | — | `{"status": "revoked"}` | `200`, `401` | Implemented (in-memory `revoked_jtis` set) |
| 4 | `POST` | `/api/v1/videos` | Bearer JWT | `ADMIN`, `ANALYST` (`require_writer`) | `VideoRegisterRequest` | `dict[str, Any]` (video record) | `201`, `401`, `403`, `422` | Partial (JSON metadata only; no file upload; in-memory dict) |
| 5 | `GET` | `/api/v1/videos/{video_id}` | Bearer JWT | Any authenticated + tenant check (`org_id` or `ADMIN`) | — | `dict[str, Any]` | `200`, `401`, `403`, `404` | Partial (in-memory dict) |
| 6 | `POST` | `/api/v1/processing-jobs` | Bearer JWT | `ADMIN`, `ANALYST` (`require_writer`) | `JobCreateRequest` | `JobResponse` | `202`, `401`, `403`, `404`, `422` | Partial (in-memory `InMemoryJobQueue`; no worker running) |
| 7 | `GET` | `/api/v1/processing-jobs/{job_id}` | Bearer JWT | Any authenticated + tenant check | — | `JobResponse` | `200`, `401`, `403`, `404` | Partial (in-memory dict) |
| 8 | `GET` | `/api/v1/processing-jobs/{job_id}/progress` | Bearer JWT | Any authenticated + tenant check | — | `{"job_id", "state", "progress_pct"}` | `200`, `401`, `403`, `404` | Partial (in-memory dict) |
| 9 | `POST` | `/api/v1/processing-jobs/{job_id}/cancel` | Bearer JWT | `ADMIN`, `ANALYST` (`require_writer`) | — | `JobResponse` | `200`, `401`, `403`, `404` | Partial (sets `cancel_requested=True`; cancels if `QUEUED`) |
| 10 | `GET` | `/api/v1/processing-jobs/{job_id}/artifacts` | Bearer JWT | Any authenticated + tenant check | — | `list[ArtifactMetadataContract]` | `200`, `401`, `403`, `404` | Partial (in-memory dict) |
| 11 | `GET` | `/api/v1/artifacts/{artifact_id}` | Bearer JWT | Any authenticated + tenant check | — | `ArtifactMetadataContract` | `200`, `401`, `403`, `404` | Partial (in-memory dict) |
| 12 | `GET` | `/api/v1/artifacts/{artifact_id}/download` | Bearer JWT | Any authenticated + tenant check | — | `FileResponse` | `200`, `401`, `403`, `404` | Partial (reads local `Path(art.storage_uri)`) |

## Missing Endpoints Required for Frontend
- **Auth:** `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `GET /api/v1/auth/me`
- **Dashboard:** `GET /api/v1/dashboard/summary`
- **Matches:** `GET/POST /api/v1/matches`, `GET/PATCH/DELETE /api/v1/matches/{match_id}`
- **Videos:** `GET /api/v1/videos` (list with pagination), `POST /api/v1/videos/upload` (multipart)
- **Jobs:** `GET /api/v1/processing-jobs` (list with pagination/filtering)
- **Analytics / Intelligence:** Player, Team, Tactical, Formation, Physical, and Report endpoints
- **AI Assistant:** Query & evidence endpoints
- **Admin:** User, Role, and Organization management endpoints

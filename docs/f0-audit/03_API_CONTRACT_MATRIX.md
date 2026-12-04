# 03. API Contract Matrix (F0 Audit)

## 1. Endpoint-to-Feature Mapping & Schema Compatibility

| Feature Area | Existing Endpoint(s) | Schema Compatibility | Missing Contracts | Required Corrections |
|---|---|---|---|---|
| **System Health** | `GET /health`, `GET /ready` | Compatible (`{"status": ...}`) | DB/Redis readiness checks | Wire `/ready` to check PostgreSQL & Redis connectivity |
| **Authentication** | `POST /api/v1/auth/revoke` | Incompatible with login flow | `LoginRequest`, `TokenResponse`, `UserProfileResponse` | Add `/login`, `/refresh`, `/me` with Pydantic schemas |
| **Video Management** | `POST /api/v1/videos`, `GET /api/v1/videos/{video_id}` | Partial (`VideoRegisterRequest` requires pre-computed `sha256` & `storage_uri`) | `VideoListResponse` (paginated), multipart upload contract | Add `GET /api/v1/videos` and `POST /api/v1/videos/upload` |
| **Job Processing** | `POST/GET /api/v1/processing-jobs/...` | Compatible (`JobCreateRequest`, `JobResponse`) | `JobListResponse` (paginated) | Add `GET /api/v1/processing-jobs` with `state` filter & pagination |
| **Artifacts** | `GET /api/v1/artifacts/{id}`, `/download` | Compatible (`ArtifactMetadataContract`, `FileResponse`) | Signed/streaming range support for video playback | Add HTTP Range support for video streaming |
| **Matches** | None | N/A | `MatchCreate`, `MatchUpdate`, `MatchResponse`, `MatchListResponse` | Implement Match CRUD router backed by `MatchORM` |
| **Players & Teams** | None | N/A | Player/Team profile & stats schemas | Implement Player/Team routers |
| **Tactical / Reports / AI** | None | N/A | Analytics, Report, AI Query schemas | Implement after ML/CV pipeline persistence is wired |

## 2. Contract & Validation Issues
- **No Pagination:** Zero list endpoints exist; no `limit`/`offset` or cursor pagination contract is defined.
- **Inconsistent Error Format:** FastAPI default `{"detail": "..."}` is used, except rate-limit middleware returns raw `Response(content='{"detail":"Rate limit exceeded"}', status_code=429)`.
- **No CORS Headers:** `CORSMiddleware` is absent from `create_app()`.

# 04. RBAC & Permission Matrix (F0 Audit)

**Source Inspected:** `python/src/phaselab/delivery/security.py`, `python/src/phaselab/delivery/api.py`

## 1. Roles Defined
`Role` enum in `delivery/security.py:18-21`:
- `ADMIN`
- `ANALYST`
- `VIEWER`

*(Note: `OWNER` and `MEMBER` roles mentioned in audit scope are not implemented.)*

## 2. Endpoint Enforcement Matrix

| Endpoint | `ADMIN` | `ANALYST` | `VIEWER` | Unauthenticated | Tenant Isolation (`org_id`) |
|---|---|---|---|---|---|
| `GET /health` | Allow | Allow | Allow | Allow (200) | N/A |
| `GET /ready` | Allow | Allow | Allow | Allow (200) | N/A |
| `POST /api/v1/auth/revoke` | Allow | Allow | Allow | Deny (401) | Self `jti` |
| `POST /api/v1/videos` | Allow | Allow | Deny (403) | Deny (401) | Sets `org_id = user.org_id` |
| `GET /api/v1/videos/{video_id}` | Allow (all orgs) | Allow (own org) | Allow (own org) | Deny (401) | Enforced (`403` cross-tenant) |
| `POST /api/v1/processing-jobs` | Allow (all orgs) | Allow (own org) | Deny (403) | Deny (401) | Enforced (`403` cross-tenant) |
| `GET /api/v1/processing-jobs/{job_id}` | Allow (all orgs) | Allow (own org) | Allow (own org) | Deny (401) | Enforced (`403` cross-tenant) |
| `GET /api/v1/processing-jobs/{job_id}/progress` | Allow (all orgs) | Allow (own org) | Allow (own org) | Deny (401) | Enforced (`403` cross-tenant) |
| `POST /api/v1/processing-jobs/{job_id}/cancel` | Allow (all orgs) | Allow (own org) | Deny (403) | Deny (401) | Enforced (`403` cross-tenant) |
| `GET /api/v1/processing-jobs/{job_id}/artifacts` | Allow (all orgs) | Allow (own org) | Allow (own org) | Deny (401) | Enforced (`403` cross-tenant) |
| `GET /api/v1/artifacts/{artifact_id}` | Allow (all orgs) | Allow (own org) | Allow (own org) | Deny (401) | Enforced (`403` cross-tenant) |
| `GET /api/v1/artifacts/{artifact_id}/download` | Allow (all orgs) | Allow (own org) | Allow (own org) | Deny (401) | Enforced (`403` cross-tenant) |

## 3. Security Gaps
- **[P0] No Login / User Store:** `create_access_token()` exists in `security.py`, but there is no user table, no `/login` endpoint, and no refresh token mechanism.
- **[P0] Hardcoded JWT Secret Fallback:** `api.py:54` falls back to `"phaselab-dev-secret-change-in-prod"` if `PHASELAB_JWT_SECRET` is unset.
- **[P1] In-Memory Revocation & Rate Limiting:** `revoked_jtis` and `InMemoryRateLimiter` reset on process restart and do not scale across workers.
- **[P2] Path Traversal Risk on Artifact Download:** `download_artifact` uses `Path(art.storage_uri)` without verifying it resolves inside a configured artifact root directory.

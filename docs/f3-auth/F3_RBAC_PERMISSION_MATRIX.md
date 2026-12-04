# F3 RBAC Permission Matrix

**Source:** `apps/web/src/lib/permissions/rbac.ts` (aligned with `python/src/phaselab/delivery/security.py`)

| Role | `videos:read` | `videos:write` | `jobs:read` | `jobs:write` | `artifacts:read` | `admin:manage` |
|---|---|---|---|---|---|---|
| `ADMIN` | Yes | Yes | Yes | Yes | Yes | Yes |
| `ANALYST` | Yes | Yes | Yes | Yes | Yes | No |
| `VIEWER` | Yes | No | Yes | No | Yes | No |

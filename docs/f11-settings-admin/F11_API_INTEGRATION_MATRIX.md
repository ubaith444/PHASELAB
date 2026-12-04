# F11 API Integration Matrix

| Feature | Endpoint | Status |
|---|---|---|
| Session Revocation | `POST /api/v1/auth/revoke` | **Integrated** via `useAuth().logout()` |
| User / Role / Audit / System Config | `/api/v1/admin/*` | **BLOCKED (Missing in FastAPI)** |

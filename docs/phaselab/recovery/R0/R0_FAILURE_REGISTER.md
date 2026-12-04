# R0 Failure Register

| ID | Severity | Failure | Root Cause |
|---|---|---|---|
| `R0-01` | **CRITICAL** | No DB/Redis persistence in API | `delivery/api.py` uses in-memory `dict`s and `InMemoryJobQueue` |
| `R0-02` | **CRITICAL** | No `/login`, `/refresh`, `/me` | Only `/api/v1/auth/revoke` exists in `delivery/api.py` |
| `R0-03` | **CRITICAL** | PostgreSQL & Redis offline | Docker Desktop daemon is not running |
| `R0-04` | **HIGH** | Missing domain APIs | 0 endpoints for Matches, Players, Tactical, Reports, AI, Admin |
| `R0-05` | **HIGH** | No worker daemon | `Dockerfile.worker` is a no-op print statement |
| `R0-06` | **LOW** | `GET http://127.0.0.1:8000/` returns 404 | FastAPI has no `/` route; UI is at `http://localhost:3000/dashboard` |

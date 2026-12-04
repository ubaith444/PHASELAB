# F12 Auth & RBAC Report

- Frontend `AuthProvider` (in-memory) + `hasPermission()`/`canWrite()` (`ADMIN`, `ANALYST`, `VIEWER`) unit-tested.
- Backend `test_phase51_security.py` unit-tested.
- Live browser login/session E2E **BLOCKED** (no `/login`, `/me`, or `CORSMiddleware`).

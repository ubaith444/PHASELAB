# R3.10 Auth & RBAC Report

- `GET /api/v1/admin/users`: `ADMIN` -> `200 OK`; `ANALYST` -> `403 Forbidden`.
- `POST /api/v1/videos/upload`: `ANALYST` -> `201 Created`; `VIEWER` -> `403 Forbidden`.
- `test_phase51_security.py`: **Passed**.

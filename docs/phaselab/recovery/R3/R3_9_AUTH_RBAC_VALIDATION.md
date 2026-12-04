# R3.9 Auth & RBAC Validation

- `GET /api/v1/admin/users`: `ADMIN` -> `200 OK`; `ANALYST` -> `403 Forbidden`.
- `POST /api/v1/videos/upload`: `ANALYST` / `ADMIN` -> `201 Created`; `VIEWER` -> `403 Forbidden`.

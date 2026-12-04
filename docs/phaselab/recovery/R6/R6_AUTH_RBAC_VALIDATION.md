# R6 Auth & RBAC Validation
- `ADMIN`: `200 OK` on `/api/v1/admin/users`; `ANALYST`: `403 Forbidden`.
- `VIEWER`: `403 Forbidden` on write endpoints.
- Weak/missing `PHASELAB_JWT_SECRET` rejected at startup (`ValueError`).

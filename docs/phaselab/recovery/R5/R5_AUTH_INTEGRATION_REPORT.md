# R5 Auth Integration Report
`/login` calls `POST /api/v1/auth/login`, stores session in-memory via `AuthProvider`, and redirects to `/dashboard`. `/settings` revokes tokens via `POST /api/v1/auth/revoke`.

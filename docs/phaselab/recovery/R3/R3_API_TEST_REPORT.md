# R3 API Test Report

- `GET /health` -> `200 OK`
- `POST /api/v1/auth/login` -> `200 OK` (returns `access_token`, `user`)
- `GET /api/v1/auth/me` -> `200 OK`
- `POST /api/v1/matches` -> `201 Created`
- `GET /api/v1/dashboard/summary` -> `200 OK` (`total_matches: 1`)
- `POST /api/v1/auth/revoke` -> `200 OK`

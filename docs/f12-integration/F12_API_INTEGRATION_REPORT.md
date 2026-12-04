# F12 API Integration Report

- **Integrated:** `GET /health`, `GET /ready`, `POST /api/v1/auth/revoke`, `GET /api/v1/processing-jobs/{job_id}`, `/progress`, `/cancel`, `/artifacts`.
- **Blocked (Missing in FastAPI):** `/login`, `/refresh`, `/me`, `CORSMiddleware`, `/matches`, `/videos/upload`, `/processing-jobs` list, `/players`, `/tactical`, `/reports`, `/assistant`, `/admin/*`.

# F3 Remaining Blockers

1. **[P0] Missing Backend Auth Endpoints:** `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `GET /api/v1/auth/me` must be implemented in `delivery/api.py`.
2. **[P0] Missing CORS Middleware:** `CORSMiddleware` must be added to `create_app()` for browser requests from `apps/web`.
3. **[P0] Infrastructure Offline:** Docker Desktop, PostgreSQL (`5432`), Redis (`6379`), and FastAPI (`8000`) are not running.

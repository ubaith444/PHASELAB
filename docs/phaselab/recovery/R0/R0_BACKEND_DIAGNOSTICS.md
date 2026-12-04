# R0 Backend Diagnostics

- **Python:** `3.11.9` in `.venv`
- **Entrypoint:** `apps/api/main.py` -> `phaselab.delivery.api.create_app()`
- **CORS:** `CORSMiddleware` added for `http://localhost:3000` and `http://127.0.0.1:3000`.
- **Root Route:** `GET /` is not defined (returns `404 Not Found`); `/health`, `/ready`, `/docs` are the active root-level routes.
- **Database & Queue:** `database/models.py` (`MatchORM`, `CameraORM`, `VideoORM`, `IngestedVideoORM`) and `database/migrations/` exist, but `delivery/api.py` does not use SQLAlchemy or Redis.
- **Worker:** `Dockerfile.worker` runs `python -c "print('PHASELAB worker ready')"` (no-op).

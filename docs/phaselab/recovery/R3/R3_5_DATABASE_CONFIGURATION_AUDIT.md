# R3.5 Database Configuration Audit

- **Root Cause Found:** `.env` specifies `PHASELAB_DATABASE_PORT=5433`, whereas Docker `phaselab-postgres` listens on port `5432`.
- **Impact:** Alembic `env.py` (which loads `.env` via `load_config()`) migrated port `5433`, while `api.py` and `worker.py` defaulted to port `5432`.
- **Fix:** Set `PHASELAB_DATABASE_PORT=5432` (or `PHASELAB_DATABASE_URL`) consistently across Alembic, `api.py`, and `worker.py`.

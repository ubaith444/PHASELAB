# R3.4 Updated Failure Register

- **Resolved:** `processing_jobs` table missing in `phaselab` DB; `job_r34_pg` durable persistence verified.
- **Remaining:** Align `alembic/env.py` DB URL with `PHASELAB_DATABASE_URL` so `alembic upgrade head` targets the exact same database as `api.py` and `worker.py`.

# R3.5 Fresh Database Tests

- Created isolated database `phaselab_r35_test` on `phaselab-postgres` (`localhost:5432`).
- Ran `PHASELAB_DATABASE_PORT=5432 PHASELAB_DATABASE_NAME=phaselab_r35_test alembic upgrade head`.
- **Tables Created by Alembic Alone:** `['alembic_version', 'cameras', 'ingested_videos', 'matches', 'processing_jobs', 'videos']` (Exit 0).

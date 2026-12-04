# R3.6 Database Target Verification

- `phaselab-postgres` (`localhost:5432`): `phaselab` and `phaselab_r35_test` both verified.
- `alembic upgrade head` with `PHASELAB_DATABASE_PORT=5432` targets `phaselab-postgres` cleanly.

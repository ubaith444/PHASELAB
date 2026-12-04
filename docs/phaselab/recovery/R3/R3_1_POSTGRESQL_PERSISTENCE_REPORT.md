# R3.1 PostgreSQL Persistence Report

- `POST /api/v1/matches` and `GET /api/v1/matches` persist to and query from PostgreSQL `matches` table (`MatchORM`).
- `Base.metadata.create_all(eng)` ensures schema tables exist on startup.

# R0 Dependency Map

`Docker Desktop` → `PostgreSQL (5432) + Redis (6379)` → `Alembic Migrations` → `FastAPI (delivery/api.py) SQLAlchemy + Redis wiring` → `Auth (/login, /refresh, /me) + Domain Routers (/matches, /videos/upload, /processing-jobs, ...)` → `Frontend R5 Integration & R6 E2E`

# Docker Architecture Report
Full-stack `docker-compose.yml` defines 5 services:
- `postgres` (`postgres:16-alpine`, port `5432`, persistent `postgres_data` volume, `pg_isready` healthcheck)
- `redis` (`redis:7-alpine`, port `6379`, persistent `redis_data` volume, `redis-cli ping` healthcheck)
- `worker` (`Dockerfile.worker`, `python -m phaselab.delivery.worker`, depends on healthy `redis` + `postgres`)
- `backend` (`Dockerfile.api`, FastAPI on port `8000`, depends on healthy `postgres` + `redis`)
- `frontend` (`Dockerfile.web` multi-stage Node 22-alpine, Next.js on port `3000`, depends on `backend`)

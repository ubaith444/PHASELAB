# R3.3 Docker Worker Report

- Updated `Dockerfile.worker`: `CMD ["python", "-m", "phaselab.delivery.worker"]` (installed `redis` package).
- Added `worker` service to `docker-compose.yml` with `restart: unless-stopped`, `PHASELAB_REDIS_URL=redis://redis:6379/0`, and `depends_on: redis: condition: service_healthy`.

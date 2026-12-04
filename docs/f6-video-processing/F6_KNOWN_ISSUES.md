# F6 Known Issues

1. `GET /api/v1/processing-jobs` list endpoint does not exist in `delivery/api.py`, so users must look up jobs by `job_id`.
2. `POST /api/v1/videos/upload` (multipart) does not exist; `POST /api/v1/videos` only accepts JSON metadata.
3. `Dockerfile.worker` is a no-op print statement; no background worker daemon is running.

# R3.9 Video Upload Report

- Implemented `POST /api/v1/videos/upload` (`UploadFile`, `require_writer` RBAC) with filename sanitization (`Path(filename).name`), empty-file rejection (`400`), SHA-256 hashing, local storage under `datasets/raw/`, and `IngestedVideoORM` persistence.
- Verified `201 Created` via `TestClient`.

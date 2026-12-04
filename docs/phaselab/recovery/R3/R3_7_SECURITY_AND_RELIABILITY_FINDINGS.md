# R3.7 Security & Reliability Findings
- JWT secret fallback removed; `PHASELAB_JWT_SECRET` >= 12 chars enforced.
- Upload streaming size limit (`413`), magic-byte check (`415`), path traversal guard, SHA-256 deduplication (`409`).
- `revoked_jtis` remains in-memory (low risk for single-instance dev; move to Redis for multi-instance prod).

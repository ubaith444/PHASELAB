# R3.12 Security Verification

- **JWT Secret:** Hardcoded fallback removed; `create_app()` enforces `PHASELAB_JWT_SECRET` >= 12 chars (`VALIDATED`).
- **Video Upload:** Streaming size limit (`413`), container magic-byte check (`415`), path traversal guard, duplicate SHA-256 (`409`), and partial-file cleanup (`VALIDATED`).
- **RBAC:** `ADMIN`, `ANALYST`, `VIEWER` enforced on all protected endpoints (`VALIDATED`).

# R3.8 Remaining Gaps

1. `videos`, `jobs`, `artifacts`, and `revoked_jtis` in `delivery/api.py` still use in-memory dicts for unit-test compatibility.
2. Multipart `/api/v1/videos/upload`, `/api/v1/players`, `/api/v1/tactical`, `/api/v1/reports`, `/api/v1/assistant/*`, and `/api/v1/admin/*` endpoints are not yet implemented in `delivery/api.py`.

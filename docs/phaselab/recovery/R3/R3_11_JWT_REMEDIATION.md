# R3.11 JWT Remediation

- Removed hardcoded `"phaselab-dev-secret-change-in-prod"` fallback from `python/src/phaselab/delivery/api.py`.
- `create_app()` now requires `PHASELAB_JWT_SECRET` (or explicit `jwt_secret`) with minimum length 12, raising `ValueError` otherwise.
- Verified `weak_secret_rejected: True`.

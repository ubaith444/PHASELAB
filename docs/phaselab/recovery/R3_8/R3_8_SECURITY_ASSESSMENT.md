# R3.8 Security Assessment
- **JWT & Upload:** Hardened (`PHASELAB_JWT_SECRET` >= 12 chars, streaming `413`, magic-byte `415`, `409` duplicate SHA-256).
- **Finding (`MEDIUM`):** `revoked_jtis` in `delivery/api.py` is process-local `set[str]`; tokens revoked on one worker/restart are not shared. Recommend Redis `SETEX`.

# R3.10 Security Verification

- **Auth & RBAC:** PBKDF2-SHA256 password hashing, HMAC-SHA256 JWTs, `require_auth` / `require_writer` / `Role.ADMIN` enforced.
- **Remaining Security Risk:** `api.py:54` still has a dev fallback JWT secret (`"phaselab-dev-secret-change-in-prod"`) when `PHASELAB_JWT_SECRET` is unset.

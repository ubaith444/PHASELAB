# F11 Security Test Report

- No `.env` contents, secrets, or raw tokens exposed in `/settings`.
- Session revocation clears in-memory state and calls `POST /api/v1/auth/revoke`.

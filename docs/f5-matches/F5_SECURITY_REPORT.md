# F5 Security Report

- **RBAC:** `canWrite(user?.role)` (`ADMIN`, `ANALYST`) is checked on `/matches` for UI controls.
- **File Upload Security:** Not yet active because multipart upload is not implemented on the backend; when implemented, backend must validate magic bytes/container, enforce size limits, and sanitize paths.

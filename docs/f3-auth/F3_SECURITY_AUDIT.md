# F3 Security Audit

- **Token Storage:** In-memory only (mitigates XSS `localStorage` exfiltration).
- **Secrets:** Zero backend secrets in `NEXT_PUBLIC_*` variables.
- **RBAC:** Frontend `hasPermission()`/`canWrite()` are UX controls only; backend `require_auth` and `require_writer` enforce security.
- **Open Backend Risks (from F0):** Hardcoded JWT secret fallback in `api.py:54`, missing `CORSMiddleware`, in-memory `revoked_jtis`.

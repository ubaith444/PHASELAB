# F3 Authentication Architecture

- **Session Storage:** In-memory React state in `AuthProvider` (`apps/web/src/lib/auth/context.tsx`). No JWTs or credentials are stored in `localStorage`.
- **Logout:** Clears local session state and calls `POST /api/v1/auth/revoke` with the active Bearer token.
- **Backend Gap:** `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, and `GET /api/v1/auth/me` do not exist in `python/src/phaselab/delivery/api.py`.

# F3 Implementation Report — API Client & Authentication

**Date:** 2026-12-04  
**Scope:** Centralized `ApiClient`, `AuthProvider`, RBAC permissions (`ADMIN`, `ANALYST`, `VIEWER`), Login UI  
**Status:** **PARTIALLY_COMPLETE (BLOCKED ON BACKEND F0.5)** — Frontend auth/RBAC/API client foundation is implemented and unit-tested, while live login/refresh/me integration is blocked until FastAPI exposes `/api/v1/auth/login`, `/refresh`, `/me`, and `CORSMiddleware`.

## Summary
- Implemented `revokeToken()` on `ApiClient` (`POST /api/v1/auth/revoke`).
- Implemented in-memory `AuthProvider` / `useAuth()` (`src/lib/auth/context.tsx`) — zero `localStorage` secret storage.
- Implemented `hasPermission()` and `canWrite()` (`src/lib/permissions/rbac.ts`) matching backend `Role` enum (`ADMIN`, `ANALYST`, `VIEWER`).
- Updated `/login` (`src/app/login/page.tsx`) with F2 design system components, password visibility toggle, and honest backend-gap error reporting.

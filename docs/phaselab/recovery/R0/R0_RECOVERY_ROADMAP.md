# R0 Recovery Roadmap (R1–R6)

1. **R1 (Backend Recovery):** Wire SQLAlchemy + Redis into `delivery/api.py`; implement `/login`, `/refresh`, `/me`, `/matches` CRUD, multipart `/videos/upload`, and `/processing-jobs` list.
2. **R2 (Infrastructure Recovery):** Start Docker Desktop, `postgres:16-alpine`, `redis:7-alpine`, run Alembic migrations, and verify worker daemon.
3. **R3 (Backend Validation):** Validate all endpoints, DB transactions, auth/RBAC, and OpenAPI contract.
4. **R4 (Frontend Recovery):** Verify Next.js build, routes, and components (already passing).
5. **R5 (Backend–Frontend Integration):** Connect `apps/web` `ApiClient` and pages to live FastAPI endpoints.
6. **R6 (E2E System Validation):** Run full Playwright/pytest/Vitest E2E workflows and failure recovery tests.

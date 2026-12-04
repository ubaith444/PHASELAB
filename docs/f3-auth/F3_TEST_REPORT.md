# F3 Test Report

- `npm run typecheck` (`tsc --noEmit`): **Passed** (0 errors).
- `npm test` (`vitest run`): **Passed** (3 files, 10/10 tests passed, including `auth-rbac.test.ts`).
- `npm run lint` (`eslint`): **Passed** (0 errors).
- `npm run build` (`next build`): **Passed** (verified in `task-193`).
- **Live FastAPI Integration Tests:** Not run (FastAPI not running; `/login`, `/refresh`, `/me` not implemented).

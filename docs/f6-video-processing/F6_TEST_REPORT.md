# F6 Test Report

- `npm test` (`vitest run`): **Passed** (includes `src/tests/video-processing.test.tsx`).
- `npm run typecheck` (`tsc --noEmit`): **Passed**.
- `npm run lint` (`eslint`): **Passed**.
- `npm run build` (`next build`): **Passed** (includes `/video-analysis` route).
- **Live E2E Tests:** **Blocked** (FastAPI/PostgreSQL/Redis/Worker offline).

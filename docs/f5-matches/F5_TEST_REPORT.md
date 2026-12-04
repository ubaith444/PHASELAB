# F5 Test Report

- `npm test` (`vitest run`): **Passed** (includes `src/tests/matches.test.tsx`).
- `npm run typecheck` (`tsc --noEmit`): **Passed**.
- `npm run lint` (`eslint`): **Passed**.
- `npm run build` (`next build`): **Passed** (includes `/matches` route).
- **Backend Integration & E2E Tests:** **Blocked** (FastAPI Match/Dataset/Upload endpoints do not exist).

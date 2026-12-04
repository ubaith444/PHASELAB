# F7 Test Report

- `npm test` (`vitest run`): **Passed** (7 files, 17/17 tests passed, including `src/tests/video-workspace.test.tsx`).
- `npm run typecheck` (`tsc --noEmit`): **Passed**.
- `npm run lint` (`eslint`): **Passed**.
- `npm run build` (`next build`): **Passed**.
- **Live E2E Playback & Overlay Tests:** **Blocked** (FastAPI/PostgreSQL/Redis/Worker offline; no Range video streaming or detection JSON/Parquet query endpoints).

# R0 Frontend Diagnostics

- **Node / npm:** `v26.13.0` / `npm 11.20.0`
- **Framework:** Next.js `16.5.0` (Turbopack), React `19.3.1`, TypeScript `^5` (`strict: true`), Tailwind CSS `4.3.3`
- **Routes Built (10):** `/`, `/_not-found`, `/dashboard`, `/login`, `/matches`, `/players`, `/reports`, `/settings`, `/tactical`, `/video-analysis`
- **Tests:** 11 Vitest suites (21/21 tests), `tsc --noEmit`, `eslint`, and `next build` all pass.
- **Status:** Operational on `http://localhost:3000`; live data flows are blocked on missing backend endpoints.

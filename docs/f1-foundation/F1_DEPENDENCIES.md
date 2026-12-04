# F1 Dependencies — `apps/web`

## Runtime Dependencies
- `next`: `16.5.0` (existing)
- `react`: `19.3.1` (existing)
- `react-dom`: `19.3.1` (existing)
- `zod`: added for runtime environment and schema validation

## Development & Testing Dependencies
- `typescript`: `^5` (`strict: true`, existing)
- `tailwindcss`: `4.3.3` / `@tailwindcss/turbopack`: `4.3.3` (existing)
- `eslint`: `^10` / `eslint-config-next`: `16.5.0` (existing)
- `vitest`, `vite`, `@vitejs/plugin-react`, `@testing-library/react`, `@testing-library/jest-dom`, `jsdom`: added for unit testing foundation (installed with `--legacy-peer-deps` due to `@types/node@^20` peerOptional range).

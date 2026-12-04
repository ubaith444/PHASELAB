# F14.2 Player API Integration Report
- `apiClient.listPlayers(token)` (`apps/web/src/lib/api/client.ts`) is wired to `GET /api/v1/players` and consumed by `apps/web/src/app/players/page.tsx`.
- Unauthenticated, empty, error, and populated `Table` states are implemented.

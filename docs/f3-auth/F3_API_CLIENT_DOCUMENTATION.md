# F3 API Client Documentation

**Source:** `apps/web/src/lib/api/client.ts`, `apps/web/src/lib/api/errors.ts`

## Implemented Methods
- `getHealth()` -> `GET /health`
- `getReady()` -> `GET /ready`
- `revokeToken(token)` -> `POST /api/v1/auth/revoke` (with `Authorization: Bearer <token>`)

## Features
- Configurable `baseUrl` and `timeoutMs` via `appConfig.api`.
- `AbortController` timeout + external `AbortSignal` forwarding.
- Normalized `ApiClientError` with `status`, `code`, `detail`, and `correlationId` (`X-Correlation-ID`).

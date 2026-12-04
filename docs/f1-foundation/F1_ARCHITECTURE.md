# F1 Architecture — PHASELAB Web (`apps/web`)

## Directory Structure
```text
apps/web/
├── .env.example              # Frontend environment variable template
├── vitest.config.ts          # Vitest + jsdom + @/* alias configuration
└── src/
    ├── app/
    │   ├── globals.css       # Light-first Tailwind v4 theme tokens
    │   ├── layout.tsx        # Root layout, Geist fonts, Metadata, Viewport, data-type="software"
    │   ├── providers.tsx     # Client-side provider boundary
    │   ├── error.tsx         # Global error boundary
    │   ├── not-found.tsx     # 404 Not Found page
    │   ├── loading.tsx       # Existing loading state
    │   ├── page.tsx          # Existing landing page
    │   ├── login/page.tsx    # Existing login page
    │   └── dashboard/        # Existing dashboard scaffold
    ├── config/
    │   ├── env.ts            # Zod runtime environment validation
    │   └── app.ts            # Centralized appConfig
    ├── lib/api/
    │   ├── errors.ts         # ApiClientError & HTTP status mapping
    │   └── client.ts         # Centralized ApiClient (timeout, AbortSignal, Bearer auth)
    └── tests/
        └── foundation.test.ts # Unit tests for env validation & ApiClient
```

import { env } from "./env";

export const appConfig = {
  name: env.NEXT_PUBLIC_APP_NAME,
  environment: env.NEXT_PUBLIC_APP_ENV,
  isProduction: env.NEXT_PUBLIC_APP_ENV === "production",
  api: {
    baseUrl: env.NEXT_PUBLIC_API_BASE_URL.replace(/\/+$/, ""),
    timeoutMs: env.NEXT_PUBLIC_API_TIMEOUT_MS,
  },
} as const;

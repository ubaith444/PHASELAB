import { appConfig } from "@/config/app";
import { ApiClientError, mapStatusToErrorCode } from "./errors";

export interface ApiRequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  timeoutMs?: number;
  token?: string | null;
}

export interface HealthResponse {
  status: string;
}

export interface ReadyResponse {
  status: string;
  queue_depth: number;
}

export type JobState =
  | "QUEUED"
  | "VALIDATING"
  | "PROCESSING"
  | "RENDERING"
  | "EXPORTING"
  | "COMPLETED"
  | "PARTIALLY_COMPLETED"
  | "FAILED"
  | "CANCELLED";

export interface JobResponse {
  job_id: string;
  video_id: string;
  state: JobState;
  progress_pct: number;
  attempts: number;
  error_message: string | null;
  artifact_ids: string[];
}

export interface JobProgressResponse {
  job_id: string;
  state: JobState;
  progress_pct: number;
}

export interface ArtifactMetadata {
  artifact_id: string;
  artifact_type: string;
  storage_uri: string;
  [key: string]: unknown;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: {
    user_id: string;
    org_id: string;
    role: "ADMIN" | "ANALYST" | "VIEWER";
  };
}

export interface DashboardSummary {
  total_matches: number;
  total_jobs: number;
  queued_jobs: number;
  completed_jobs: number;
  failed_jobs: number;
}

export interface MatchRecord {
  match_id: string;
  org_id: string;
  competition: string;
  season: string;
  home_team: string;
  away_team: string;
  match_date: string;
  venue?: string | null;
  created_at: string;
}

export interface PlayerRecord {
  player_id: string;
  name: string;
  team_name: string | null;
  position: string | null;
}

export class ApiClient {
  private readonly baseUrl: string;
  private readonly defaultTimeoutMs: number;

  constructor(
    baseUrl: string = appConfig.api.baseUrl,
    defaultTimeoutMs: number = appConfig.api.timeoutMs
  ) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.defaultTimeoutMs = defaultTimeoutMs;
  }

  async request<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
    const {
      body,
      timeoutMs = this.defaultTimeoutMs,
      token,
      headers: customHeaders,
      signal: externalSignal,
      ...rest
    } = options;

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort("timeout"), timeoutMs);

    const onExternalAbort = () => controller.abort(externalSignal?.reason);
    if (externalSignal) {
      if (externalSignal.aborted) {
        clearTimeout(timer);
        throw new ApiClientError({
          message: "Request aborted",
          status: 0,
          code: "ABORTED",
        });
      }
      externalSignal.addEventListener("abort", onExternalAbort, { once: true });
    }

    const headers = new Headers(customHeaders);
    if (body !== undefined && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }

    const url = `${this.baseUrl}${path.startsWith("/") ? path : `/${path}`}`;

    try {
      const response = await fetch(url, {
        ...rest,
        headers,
        body: body !== undefined ? JSON.stringify(body) : undefined,
        signal: controller.signal,
      });

      const correlationId = response.headers.get("X-Correlation-ID") ?? undefined;

      if (!response.ok) {
        let detail = response.statusText || "Request failed";
        try {
          const errJson = (await response.json()) as { detail?: unknown };
          if (typeof errJson.detail === "string") {
            detail = errJson.detail;
          }
        } catch {
          // Ignore non-JSON error bodies
        }

        throw new ApiClientError({
          message: detail,
          status: response.status,
          code: mapStatusToErrorCode(response.status),
          detail,
          correlationId,
        });
      }

      if (response.status === 204) {
        return undefined as T;
      }

      return (await response.json()) as T;
    } catch (error) {
      if (error instanceof ApiClientError) {
        throw error;
      }
      if (error instanceof DOMException && error.name === "AbortError") {
        const isTimeout = controller.signal.reason === "timeout";
        throw new ApiClientError({
          message: isTimeout ? "Request timed out" : "Request aborted",
          status: 0,
          code: isTimeout ? "TIMEOUT_ERROR" : "ABORTED",
        });
      }
      throw new ApiClientError({
        message: error instanceof Error ? error.message : "Network error",
        status: 0,
        code: "NETWORK_ERROR",
      });
    } finally {
      clearTimeout(timer);
      if (externalSignal) {
        externalSignal.removeEventListener("abort", onExternalAbort);
      }
    }
  }

  getHealth(options?: ApiRequestOptions): Promise<HealthResponse> {
    return this.request<HealthResponse>("/health", { ...options, method: "GET" });
  }

  getReady(options?: ApiRequestOptions): Promise<ReadyResponse> {
    return this.request<ReadyResponse>("/ready", { ...options, method: "GET" });
  }

  revokeToken(token: string, options?: ApiRequestOptions): Promise<{ status: string }> {
    return this.request<{ status: string }>("/api/v1/auth/revoke", {
      ...options,
      method: "POST",
      token,
    });
  }

  getProcessingJob(jobId: string, token: string, options?: ApiRequestOptions): Promise<JobResponse> {
    return this.request<JobResponse>(`/api/v1/processing-jobs/${encodeURIComponent(jobId)}`, {
      ...options,
      method: "GET",
      token,
    });
  }

  getJobProgress(
    jobId: string,
    token: string,
    options?: ApiRequestOptions
  ): Promise<JobProgressResponse> {
    return this.request<JobProgressResponse>(
      `/api/v1/processing-jobs/${encodeURIComponent(jobId)}/progress`,
      { ...options, method: "GET", token }
    );
  }

  cancelProcessingJob(
    jobId: string,
    token: string,
    options?: ApiRequestOptions
  ): Promise<JobResponse> {
    return this.request<JobResponse>(
      `/api/v1/processing-jobs/${encodeURIComponent(jobId)}/cancel`,
      { ...options, method: "POST", token }
    );
  }

  listJobArtifacts(
    jobId: string,
    token: string,
    options?: ApiRequestOptions
  ): Promise<ArtifactMetadata[]> {
    return this.request<ArtifactMetadata[]>(
      `/api/v1/processing-jobs/${encodeURIComponent(jobId)}/artifacts`,
      { ...options, method: "GET", token }
    );
  }

  login(email: string, password: string, options?: ApiRequestOptions): Promise<LoginResponse> {
    return this.request<LoginResponse>("/api/v1/auth/login", {
      ...options,
      method: "POST",
      body: { email, password },
    });
  }

  getDashboardSummary(token: string, options?: ApiRequestOptions): Promise<DashboardSummary> {
    return this.request<DashboardSummary>("/api/v1/dashboard/summary", {
      ...options,
      method: "GET",
      token,
    });
  }

  listMatches(token: string, options?: ApiRequestOptions): Promise<MatchRecord[]> {
    return this.request<MatchRecord[]>("/api/v1/matches", {
      ...options,
      method: "GET",
      token,
    });
  }

  createMatch(
    payload: {
      competition: string;
      season: string;
      home_team: string;
      away_team: string;
      match_date: string;
      venue?: string;
    },
    token: string,
    options?: ApiRequestOptions
  ): Promise<MatchRecord> {
    return this.request<MatchRecord>("/api/v1/matches", {
      ...options,
      method: "POST",
      body: payload,
      token,
    });
  }

  listPlayers(token: string, options?: ApiRequestOptions): Promise<PlayerRecord[]> {
    return this.request<PlayerRecord[]>("/api/v1/players", {
      ...options,
      method: "GET",
      token,
    });
  }
}

export const apiClient = new ApiClient();

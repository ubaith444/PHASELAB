import { describe, expect, it, vi, beforeEach } from "vitest";
import { validateEnv } from "@/config/env";
import { ApiClient } from "@/lib/api/client";
import { ApiClientError } from "@/lib/api/errors";

describe("validateEnv", () => {
  it("uses safe defaults when optional env vars are omitted", () => {
    const result = validateEnv({});
    expect(result.NEXT_PUBLIC_API_BASE_URL).toBe("http://localhost:8000");
    expect(result.NEXT_PUBLIC_APP_NAME).toBe("PHASELAB");
    expect(result.NEXT_PUBLIC_APP_ENV).toBe("development");
    expect(result.NEXT_PUBLIC_API_TIMEOUT_MS).toBe(15000);
  });

  it("throws a descriptive error on invalid API URL", () => {
    expect(() =>
      validateEnv({ NEXT_PUBLIC_API_BASE_URL: "not-a-valid-url" })
    ).toThrow(/Invalid frontend environment configuration/);
  });
});

describe("ApiClient", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("returns parsed JSON on 200 OK", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ status: "ok" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );
    vi.stubGlobal("fetch", fetchMock);

    const client = new ApiClient("http://localhost:8000", 5000);
    const res = await client.getHealth();
    expect(res).toEqual({ status: "ok" });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("throws ApiClientError with UNAUTHORIZED code on 401", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: "Missing or invalid Bearer token" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      })
    );
    vi.stubGlobal("fetch", fetchMock);

    const client = new ApiClient("http://localhost:8000", 5000);
    await expect(client.getReady()).rejects.toMatchObject({
      name: "ApiClientError",
      status: 401,
      code: "UNAUTHORIZED",
      detail: "Missing or invalid Bearer token",
    });
  });

  it("throws ApiClientError with ABORTED when signal is already aborted", async () => {
    const controller = new AbortController();
    controller.abort();

    const client = new ApiClient("http://localhost:8000", 5000);
    await expect(
      client.getHealth({ signal: controller.signal })
    ).rejects.toBeInstanceOf(ApiClientError);
  });
});

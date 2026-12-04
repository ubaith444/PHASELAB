import { describe, expect, it, vi, beforeEach } from "vitest";
import { canWrite, hasPermission } from "@/lib/permissions/rbac";
import { ApiClient } from "@/lib/api/client";

describe("RBAC permissions", () => {
  it("grants admin:manage only to ADMIN", () => {
    expect(hasPermission("ADMIN", "admin:manage")).toBe(true);
    expect(hasPermission("ANALYST", "admin:manage")).toBe(false);
    expect(hasPermission("VIEWER", "admin:manage")).toBe(false);
    expect(hasPermission(undefined, "admin:manage")).toBe(false);
  });

  it("allows write operations for ADMIN and ANALYST, denies VIEWER", () => {
    expect(canWrite("ADMIN")).toBe(true);
    expect(canWrite("ANALYST")).toBe(true);
    expect(canWrite("VIEWER")).toBe(false);
  });
});

describe("ApiClient.revokeToken", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("posts to /api/v1/auth/revoke with Bearer token", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ status: "revoked" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );
    vi.stubGlobal("fetch", fetchMock);

    const client = new ApiClient("http://localhost:8000", 5000);
    const res = await client.revokeToken("test-jwt-token");
    expect(res).toEqual({ status: "revoked" });

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = init.headers as Headers;
    expect(headers.get("Authorization")).toBe("Bearer test-jwt-token");
  });
});

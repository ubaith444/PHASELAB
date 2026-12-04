import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import DashboardPage from "@/app/dashboard/page";
import { AuthProvider } from "@/lib/auth/context";
import { apiClient } from "@/lib/api/client";

describe("DashboardPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders real health and ready metrics when backend responds", async () => {
    vi.spyOn(apiClient, "getHealth").mockResolvedValue({ status: "ok" });
    vi.spyOn(apiClient, "getReady").mockResolvedValue({
      status: "ready",
      queue_depth: 2,
    });

    render(
      <AuthProvider>
        <DashboardPage />
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("ok")).toBeTruthy();
      expect(screen.getByText("ready")).toBeTruthy();
      expect(screen.getByText("2")).toBeTruthy();
    });
  });

  it("renders unavailable alert when backend is unreachable", async () => {
    vi.spyOn(apiClient, "getHealth").mockRejectedValue(new Error("Network error"));
    vi.spyOn(apiClient, "getReady").mockRejectedValue(new Error("Network error"));

    render(
      <AuthProvider>
        <DashboardPage />
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Backend API Unavailable")).toBeTruthy();
    });
  });
});

import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import VideoAnalysisPage from "@/app/video-analysis/page";
import { AuthProvider } from "@/lib/auth/context";
import { apiClient } from "@/lib/api/client";

describe("VideoAnalysisPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders job inspection form and honest backend capabilities notice", () => {
    render(
      <AuthProvider>
        <VideoAnalysisPage />
      </AuthProvider>
    );

    expect(screen.getByText("Video Processing & Job Management")).toBeTruthy();
    expect(screen.getByText("Backend Capabilities & Blockers")).toBeTruthy();
    expect(screen.getByText("No Job Selected")).toBeTruthy();
  });

  it("calls /api/v1/processing-jobs/{job_id} via ApiClient", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          job_id: "job_abc",
          video_id: "vid_123",
          state: "PROCESSING",
          progress_pct: 50,
          attempts: 1,
          error_message: null,
          artifact_ids: [],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );
    vi.stubGlobal("fetch", fetchMock);

    const job = await apiClient.getProcessingJob("job_abc", "jwt-token");
    expect(job.state).toBe("PROCESSING");
    expect(job.progress_pct).toBe(50);
  });
});

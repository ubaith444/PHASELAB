"use client";

import { useState, type FormEvent } from "react";
import { apiClient, type JobResponse, type ArtifactMetadata } from "@/lib/api/client";
import { ApiClientError } from "@/lib/api/errors";
import { useAuth } from "@/lib/auth/context";
import { canWrite } from "@/lib/permissions/rbac";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Badge } from "@/components/ui/Primitives";
import { Alert, EmptyState, Progress } from "@/components/ui/FeedbackAndData";
import { VideoPlayer } from "@/features/video-analysis/VideoPlayer";
import {
  OverlayControls,
  type OverlayLayer,
} from "@/features/video-analysis/OverlayControls";

export default function VideoAnalysisPage() {
  const { user, token, isAuthenticated } = useAuth();
  const [jobId, setJobId] = useState("");
  const [job, setJob] = useState<JobResponse | null>(null);
  const [artifacts, setArtifacts] = useState<ArtifactMetadata[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [layers, setLayers] = useState<OverlayLayer[]>([
    { id: "player-det", label: "Player Detections", provenance: "UNAVAILABLE", available: false, enabled: false },
    { id: "ball-det", label: "Ball Detection", provenance: "UNAVAILABLE", available: false, enabled: false },
    { id: "team-cls", label: "Team Classification", provenance: "UNAVAILABLE", available: false, enabled: false },
    { id: "tracking", label: "Tracking Trajectories", provenance: "UNAVAILABLE", available: false, enabled: false },
  ]);

  function handleToggleLayer(id: string) {
    setLayers((prev) =>
      prev.map((layer) =>
        layer.id === id && layer.available ? { ...layer, enabled: !layer.enabled } : layer
      )
    );
  }

  async function handleInspectJob(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (!jobId.trim()) {
      setError("Enter a valid Job ID (e.g. job_...).");
      return;
    }
    if (!token) {
      setError("Authentication required to query /api/v1/processing-jobs/{job_id}.");
      return;
    }

    setLoading(true);
    try {
      const [jobRes, artRes] = await Promise.all([
        apiClient.getProcessingJob(jobId.trim(), token),
        apiClient.listJobArtifacts(jobId.trim(), token),
      ]);
      setJob(jobRes);
      setArtifacts(artRes);
    } catch (err) {
      setJob(null);
      setArtifacts([]);
      setError(
        err instanceof ApiClientError
          ? `${err.code}: ${err.detail}`
          : "Failed to retrieve processing job."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleCancelJob() {
    if (!job || !token) return;
    setError(null);
    setLoading(true);
    try {
      const updated = await apiClient.cancelProcessingJob(job.job_id, token);
      setJob(updated);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? `${err.code}: ${err.detail}`
          : "Failed to cancel job."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Video Processing & Job Management"
        description="Inspect processing jobs, progress, and output artifacts."
        actions={
          <Badge variant={isAuthenticated ? "accent" : "neutral"}>
            {isAuthenticated && user ? user.role : "Unauthenticated"}
          </Badge>
        }
      />

      <Alert variant="info" title="Backend Capabilities & Blockers">
        Job lookup (<code>GET /api/v1/processing-jobs/&#123;job_id&#125;</code>), progress,
        cancel, and artifact listing are integrated. Job list pagination (
        <code>GET /api/v1/processing-jobs</code>) and multipart video upload (
        <code>POST /api/v1/videos/upload</code>) are blocked on backend F0.5.
      </Alert>

      <form
        onSubmit={handleInspectJob}
        className="flex flex-col gap-3 rounded-lg border border-border bg-surface p-4 sm:flex-row sm:items-end"
      >
        <div className="flex-1">
          <label htmlFor="job-id" className="mb-1 block text-xs font-medium text-foreground">
            Processing Job ID
          </label>
          <Input
            id="job-id"
            value={jobId}
            onChange={(e) => setJobId(e.target.value)}
            placeholder="job_1234567890ab"
          />
        </div>
        <Button type="submit" disabled={loading}>
          {loading ? "Loading..." : "Inspect Job"}
        </Button>
      </form>

      {error ? (
        <Alert variant="danger" title="Job Lookup Error">
          {error}
        </Alert>
      ) : null}

      {job ? (
        <section className="space-y-4 rounded-lg border border-border bg-surface p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-xs font-mono text-foreground-muted">{job.job_id}</p>
              <h2 className="text-base font-semibold text-foreground">
                Video: {job.video_id}
              </h2>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant={job.state === "FAILED" ? "danger" : "accent"}>
                {job.state}
              </Badge>
              {canWrite(user?.role) &&
              (job.state === "QUEUED" || job.state === "PROCESSING") ? (
                <Button variant="danger" size="sm" onClick={() => void handleCancelJob()}>
                  Cancel Job
                </Button>
              ) : null}
            </div>
          </div>

          <Progress value={job.progress_pct} label="Processing Progress" />

          {job.error_message ? (
            <Alert variant="danger" title="Worker Error">
              {job.error_message}
            </Alert>
          ) : null}

          <div className="pt-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-foreground-muted">
              Artifacts ({artifacts.length})
            </h3>
            {artifacts.length === 0 ? (
              <p className="mt-1 text-sm text-foreground-muted">
                No artifacts available for this job yet.
              </p>
            ) : (
              <ul className="mt-2 divide-y divide-border rounded-md border border-border">
                {artifacts.map((art) => (
                  <li
                    key={art.artifact_id}
                    className="flex items-center justify-between px-3 py-2 text-sm"
                  >
                    <span className="font-mono text-xs">{art.artifact_id}</span>
                    <Badge variant="neutral">{art.artifact_type}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      ) : (
        <EmptyState
          title="No Job Selected"
          description="Enter a processing job ID above to inspect real-time status, progress, and artifacts."
        />
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <VideoPlayer src={null} title="Match Footage" />
        </div>
        <div>
          <OverlayControls layers={layers} onToggle={handleToggleLayer} />
        </div>
      </div>
    </div>
  );
}

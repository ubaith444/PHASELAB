"use client";

import { useCallback, useEffect, useState } from "react";
import { apiClient, type HealthResponse, type ReadyResponse } from "@/lib/api/client";
import { ApiClientError } from "@/lib/api/errors";
import { useAuth } from "@/lib/auth/context";
import { canWrite } from "@/lib/permissions/rbac";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Primitives";
import { Alert, EmptyState, StatDisplay } from "@/components/ui/FeedbackAndData";

interface SystemStatusState {
  loading: boolean;
  health: HealthResponse | null;
  ready: ReadyResponse | null;
  error: string | null;
  lastChecked: string | null;
}

export default function DashboardPage() {
  const { user, isAuthenticated } = useAuth();
  const [system, setSystem] = useState<SystemStatusState>({
    loading: true,
    health: null,
    ready: null,
    error: null,
    lastChecked: null,
  });

  const refreshSystemStatus = useCallback(async () => {
    setSystem((prev) => ({ ...prev, loading: true, error: null }));
    try {
      const [health, ready] = await Promise.all([
        apiClient.getHealth(),
        apiClient.getReady(),
      ]);
      setSystem({
        loading: false,
        health,
        ready,
        error: null,
        lastChecked: new Date().toLocaleTimeString(),
      });
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? `${err.code}: ${err.detail}`
          : "Unable to reach FastAPI backend.";
      setSystem({
        loading: false,
        health: null,
        ready: null,
        error: message,
        lastChecked: new Date().toLocaleTimeString(),
      });
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([apiClient.getHealth(), apiClient.getReady()])
      .then(([health, ready]) => {
        if (!active) return;
        setSystem({
          loading: false,
          health,
          ready,
          error: null,
          lastChecked: new Date().toLocaleTimeString(),
        });
      })
      .catch((err) => {
        if (!active) return;
        const message =
          err instanceof ApiClientError
            ? `${err.code}: ${err.detail}`
            : "Unable to reach FastAPI backend.";
        setSystem({
          loading: false,
          health: null,
          ready: null,
          error: message,
          lastChecked: new Date().toLocaleTimeString(),
        });
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dashboard"
        description="Operational status and football intelligence overview."
        actions={
          <div className="flex items-center gap-2">
            {isAuthenticated && user ? (
              <Badge variant="accent">{user.role}</Badge>
            ) : (
              <Badge variant="neutral">Unauthenticated</Badge>
            )}
            <Button
              variant="secondary"
              size="sm"
              onClick={() => void refreshSystemStatus()}
              disabled={system.loading}
            >
              {system.loading ? "Checking..." : "Refresh"}
            </Button>
          </div>
        }
      />

      {/* System Health (Real /health & /ready) */}
      <section aria-labelledby="system-health-heading" className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 id="system-health-heading" className="text-sm font-semibold text-foreground">
            System Health
          </h2>
          {system.lastChecked ? (
            <span className="text-xs font-mono text-foreground-muted">
              Checked: {system.lastChecked}
            </span>
          ) : null}
        </div>

        {system.error ? (
          <Alert variant="warning" title="Backend API Unavailable">
            {system.error}
          </Alert>
        ) : null}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <StatDisplay
            label="FastAPI /health"
            value={system.loading ? "Checking..." : system.health?.status ?? "Unavailable"}
            hint="Source: GET /health"
          />
          <StatDisplay
            label="Readiness /ready"
            value={system.loading ? "Checking..." : system.ready?.status ?? "Unavailable"}
            hint="Source: GET /ready"
          />
          <StatDisplay
            label="Queue Depth"
            value={system.loading ? "—" : system.ready?.queue_depth ?? "Unavailable"}
            hint="In-memory queue (GET /ready)"
          />
        </div>
      </section>

      {/* Unavailable Backend Modules (Honest State — No Fake Metrics) */}
      <section aria-labelledby="modules-heading" className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <h2 id="modules-heading" className="sr-only">
          Intelligence Modules
        </h2>

        <EmptyState
          title="Match Intelligence Unavailable"
          description="Requires GET /api/v1/matches and GET /api/v1/dashboard/summary on the FastAPI backend."
          action={
            canWrite(user?.role) ? (
              <Badge variant="neutral">Write role ready</Badge>
            ) : (
              <Badge variant="neutral">Blocked on backend API</Badge>
            )
          }
        />

        <EmptyState
          title="Video Processing Monitor Unavailable"
          description="Requires GET /api/v1/processing-jobs list endpoint and persistent worker queue."
          action={<Badge variant="neutral">Blocked on backend API</Badge>}
        />

        <EmptyState
          title="Team & Player Intelligence Unavailable"
          description="Requires validated tracking, team classification, and player profile endpoints."
          action={<Badge variant="neutral">Blocked on backend API</Badge>}
        />

        <EmptyState
          title="Analytical Insights Unavailable"
          description="Requires persisted MEASURED / PREDICTED / INFERRED match analytics endpoints."
          action={<Badge variant="neutral">Blocked on backend API</Badge>}
        />
      </section>
    </div>
  );
}

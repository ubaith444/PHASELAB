"use client";

import { useAuth } from "@/lib/auth/context";
import { hasPermission } from "@/lib/permissions/rbac";
import { PageHeader } from "@/components/layout/PageHeader";
import { Alert, EmptyState } from "@/components/ui/FeedbackAndData";
import { Badge } from "@/components/ui/Primitives";
import { Button } from "@/components/ui/Button";

export default function SettingsPage() {
  const { user, isAuthenticated, logout } = useAuth();
  const isAdmin = hasPermission(user?.role, "admin:manage");

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings & Administration"
        description="Session security, workspace preferences, and role-based administration."
        actions={
          isAuthenticated && user ? (
            <Button variant="secondary" size="sm" onClick={() => void logout()}>
              Revoke Session
            </Button>
          ) : (
            <Badge variant="neutral">Unauthenticated</Badge>
          )
        }
      />

      <section aria-labelledby="session-heading" className="rounded-lg border border-border bg-surface p-5">
        <h2 id="session-heading" className="text-sm font-semibold text-foreground">
          Current Session
        </h2>
        {isAuthenticated && user ? (
          <dl className="mt-3 grid grid-cols-1 gap-3 text-sm sm:grid-cols-3">
            <div>
              <dt className="text-xs text-foreground-muted">User ID</dt>
              <dd className="font-mono text-foreground">{user.user_id}</dd>
            </div>
            <div>
              <dt className="text-xs text-foreground-muted">Organization</dt>
              <dd className="font-mono text-foreground">{user.org_id}</dd>
            </div>
            <div>
              <dt className="text-xs text-foreground-muted">Role</dt>
              <dd>
                <Badge variant="accent">{user.role}</Badge>
              </dd>
            </div>
          </dl>
        ) : (
          <p className="mt-2 text-sm text-foreground-muted">
            No active session. Sign in to manage account and workspace settings.
          </p>
        )}
      </section>

      <Alert variant="warning" title="Administration Backend Endpoints Missing">
        <code>phaselab/delivery/api.py</code> does not yet expose{" "}
        <code>/api/v1/admin/users</code>, <code>/api/v1/admin/roles</code>, or{" "}
        <code>/api/v1/admin/audit-logs</code> endpoints.
      </Alert>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <EmptyState
          title="User & Role Management Unavailable"
          description={
            isAdmin
              ? "Requires /api/v1/admin/users and /api/v1/admin/roles endpoints."
              : "Requires ADMIN role and backend /api/v1/admin/* endpoints."
          }
          action={<Badge variant="neutral">{isAdmin ? "ADMIN" : "Restricted"}</Badge>}
        />
        <EmptyState
          title="Audit Logs & System Config Unavailable"
          description="Requires persistent backend audit log and configuration APIs."
          action={<Badge variant="neutral">UNAVAILABLE</Badge>}
        />
      </div>
    </div>
  );
}

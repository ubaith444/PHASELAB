"use client";

import { useAuth } from "@/lib/auth/context";
import { canWrite } from "@/lib/permissions/rbac";
import { PageHeader } from "@/components/layout/PageHeader";
import { Alert, EmptyState } from "@/components/ui/FeedbackAndData";
import { Badge } from "@/components/ui/Primitives";
import { Button } from "@/components/ui/Button";

export default function ReportsPage() {
  const { user } = useAuth();
  const writable = canWrite(user?.role);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports & AI Assistant"
        description="Evidence-grounded match reports and natural-language analytical queries."
        actions={
          <Button variant="primary" size="sm" disabled>
            Generate Report (Backend Blocked)
          </Button>
        }
      />

      <Alert variant="warning" title="Reports & AI Assistant Backend Endpoints Missing">
        <code>phaselab/delivery/api.py</code> does not yet expose{" "}
        <code>/api/v1/reports</code> or <code>/api/v1/assistant/query</code> endpoints.
        Unverified or synthetic AI responses are strictly prohibited.
      </Alert>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <EmptyState
          title="Analytical Reports Unavailable"
          description="Requires GET/POST /api/v1/reports backed by validated match and tracking outputs."
          action={
            <Badge variant={writable ? "accent" : "neutral"}>
              {writable ? "Write Role Ready" : "Blocked on Backend F0.5"}
            </Badge>
          }
        />
        <EmptyState
          title="PHASELAB AI Assistant Unavailable"
          description="Requires evidence-grounded /api/v1/assistant/query endpoint with source citations."
          action={<Badge variant="neutral">UNAVAILABLE</Badge>}
        />
      </div>
    </div>
  );
}

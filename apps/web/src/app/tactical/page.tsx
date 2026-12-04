"use client";

import { PageHeader } from "@/components/layout/PageHeader";
import { Alert, EmptyState } from "@/components/ui/FeedbackAndData";
import { Badge } from "@/components/ui/Primitives";

export default function TacticalPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Tactical Intelligence"
        description="Formation analysis, spatial compactness, heatmaps, and passing networks."
        actions={<Badge variant="neutral">Backend Blocked</Badge>}
      />

      <Alert variant="warning" title="Tactical & Spatial Backend Endpoints Missing">
        <code>phaselab/delivery/api.py</code> does not yet expose tactical, formation,
        calibrated spatial, heatmap, or passing-event endpoints. Synthetic heatmaps and
        inferred passing networks are strictly prohibited.
      </Alert>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <EmptyState
          title="Formation & Spatial Analysis Unavailable"
          description="Requires calibrated pitch coordinates and validated team tracking outputs."
          action={<Badge variant="neutral">UNAVAILABLE</Badge>}
        />
        <EmptyState
          title="Heatmaps & Passing Networks Unavailable"
          description="Requires validated player-position observations and verified passing-event data."
          action={<Badge variant="neutral">INSUFFICIENT DATA</Badge>}
        />
      </div>
    </div>
  );
}

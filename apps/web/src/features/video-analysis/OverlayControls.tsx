"use client";

import { Badge } from "@/components/ui/Primitives";

export type OverlayProvenance = "MEASURED" | "PREDICTED" | "INFERRED" | "UNAVAILABLE";

export interface OverlayLayer {
  id: string;
  label: string;
  provenance: OverlayProvenance;
  available: boolean;
  enabled: boolean;
}

export function OverlayControls({
  layers,
  onToggle,
}: {
  layers: OverlayLayer[];
  onToggle: (id: string) => void;
}) {
  return (
    <div className="space-y-3 rounded-lg border border-border bg-surface p-4">
      <h3 className="text-sm font-semibold text-foreground">CV Overlay Layers</h3>
      <ul className="divide-y divide-border">
        {layers.map((layer) => (
          <li key={layer.id} className="flex items-center justify-between py-2.5 text-sm">
            <label className="flex items-center gap-2.5">
              <input
                type="checkbox"
                checked={layer.enabled}
                disabled={!layer.available}
                onChange={() => onToggle(layer.id)}
                className="h-4 w-4 rounded border-border accent-accent disabled:opacity-50"
              />
              <span className={layer.available ? "text-foreground" : "text-foreground-muted"}>
                {layer.label}
              </span>
            </label>
            <Badge variant={layer.available ? "accent" : "neutral"}>
              {layer.provenance}
            </Badge>
          </li>
        ))}
      </ul>
    </div>
  );
}

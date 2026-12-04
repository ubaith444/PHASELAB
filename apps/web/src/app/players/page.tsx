"use client";

import { useEffect, useState } from "react";
import { apiClient, type PlayerRecord } from "@/lib/api/client";
import { ApiClientError } from "@/lib/api/errors";
import { useAuth } from "@/lib/auth/context";
import { PageHeader } from "@/components/layout/PageHeader";
import { Alert, EmptyState } from "@/components/ui/FeedbackAndData";
import { Badge } from "@/components/ui/Primitives";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/Table";

export default function PlayersPage() {
  const { user, token, isAuthenticated } = useAuth();
  const [players, setPlayers] = useState<PlayerRecord[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    let active = true;
    apiClient
      .listPlayers(token)
      .then((rows) => {
        if (!active) return;
        setPlayers(rows);
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiClientError ? err.detail : "Failed to load players."
        );
      });
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Player Intelligence"
        description="Player profiles, tracking trajectories, and physical performance analytics."
        actions={
          <Badge variant={isAuthenticated ? "accent" : "neutral"}>
            {isAuthenticated && user ? user.role : "Unauthenticated"}
          </Badge>
        }
      />

      {error ? (
        <Alert variant="danger" title="Player API Error">
          {error}
        </Alert>
      ) : null}

      {!isAuthenticated ? (
        <EmptyState
          title="Sign in to view players"
          description="Player profiles are loaded from GET /api/v1/players with Bearer authentication."
        />
      ) : players.length === 0 ? (
        <EmptyState
          title="No Players Recorded"
          description="No player profiles are currently stored in PostgreSQL for this organization."
        />
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Team</TableHead>
              <TableHead>Position</TableHead>
              <TableHead>ID</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {players.map((p) => (
              <TableRow key={p.player_id}>
                <TableCell className="font-medium">{p.name}</TableCell>
                <TableCell>{p.team_name ?? "—"}</TableCell>
                <TableCell>{p.position ?? "—"}</TableCell>
                <TableCell className="font-mono text-xs">{p.player_id}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}

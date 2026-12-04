"use client";

import { useEffect, useState } from "react";
import { apiClient, type MatchRecord } from "@/lib/api/client";
import { ApiClientError } from "@/lib/api/errors";
import { useAuth } from "@/lib/auth/context";
import { canWrite } from "@/lib/permissions/rbac";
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

export default function MatchesPage() {
  const { user, token, isAuthenticated } = useAuth();
  const writable = canWrite(user?.role);
  const [matches, setMatches] = useState<MatchRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    let active = true;
    apiClient
      .listMatches(token)
      .then((rows) => {
        if (!active) return;
        setMatches(rows);
        setLoading(false);
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiClientError ? err.detail : "Failed to load matches."
        );
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Matches"
        description="Match metadata, associated video assets, and dataset provenance."
        actions={
          <Badge variant={writable ? "accent" : "neutral"}>
            {isAuthenticated && user ? user.role : "Unauthenticated"}
          </Badge>
        }
      />

      {error ? (
        <Alert variant="danger" title="Match API Error">
          {error}
        </Alert>
      ) : null}

      {!isAuthenticated ? (
        <EmptyState
          title="Sign in to view matches"
          description="Matches are loaded from GET /api/v1/matches with Bearer authentication."
        />
      ) : loading ? (
        <p className="text-sm text-foreground-muted">Loading matches...</p>
      ) : matches.length === 0 ? (
        <EmptyState
          title="No Matches Found"
          description="No matches are currently stored in PostgreSQL for this organization."
        />
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Match</TableHead>
              <TableHead>Competition</TableHead>
              <TableHead>Season</TableHead>
              <TableHead>Date</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {matches.map((m) => (
              <TableRow key={m.match_id}>
                <TableCell className="font-medium">
                  {m.home_team} vs {m.away_team}
                </TableCell>
                <TableCell>{m.competition}</TableCell>
                <TableCell>{m.season}</TableCell>
                <TableCell className="font-mono text-xs">{m.match_date}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </div>
  );
}

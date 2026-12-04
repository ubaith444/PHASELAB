"""Phase 4.4: Evidence-Grounded AI Football Analyst Assistant."""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field


class EvidencePackage(BaseModel):
    match_id: str
    verified_metrics: dict[str, float] = Field(default_factory=dict)
    source_timestamps_ms: list[float] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class AnalystResponse(BaseModel):
    query: str
    intent: str
    answer: str
    evidence: EvidencePackage
    claims_verified: bool
    refused_unsupported: bool = False


def route_query(query: str) -> str:
    q = query.lower()
    if any(w in q for w in ("distance", "speed", "sprint", "hsr")):
        return "PHYSICAL_PERFORMANCE"
    if any(w in q for w in ("press", "formation", "width", "length", "tactic")):
        return "TACTICAL_ANALYSIS"
    if any(w in q for w in ("pass", "shot", "tackle", "event")):
        return "EVENT_ANALYSIS"
    return "MATCH_SUMMARY"


def verify_numerical_claims(text: str, allowed_numbers: set[float], tol: float = 0.05) -> bool:
    """Verify every numeric literal in `text` originates from `allowed_numbers`."""
    found = [float(m) for m in re.findall(r"\b\d+(?:\.\d+)?\b", text)]
    for val in found:
        if not any(abs(val - a) <= tol for a in allowed_numbers):
            return False
    return True


def answer_analyst_query(query: str, evidence: EvidencePackage) -> AnalystResponse:
    """Generate deterministic, evidence-grounded response with claim verification."""
    intent = route_query(query)
    if not evidence.verified_metrics:
        return AnalystResponse(
            query=query,
            intent=intent,
            answer="Insufficient verified evidence to answer this query numerically.",
            evidence=evidence,
            claims_verified=True,
            refused_unsupported=True,
        )

    parts = [f"{k}={v:.2f}" for k, v in sorted(evidence.verified_metrics.items())]
    draft = f"[{intent}] Verified metrics for {evidence.match_id}: " + ", ".join(parts) + "."
    allowed = set(evidence.verified_metrics.values())
    ok = verify_numerical_claims(draft, allowed)
    if not ok:
        return AnalystResponse(
            query=query,
            intent=intent,
            answer="Refused: numerical claim verification failed.",
            evidence=evidence,
            claims_verified=False,
            refused_unsupported=True,
        )
    return AnalystResponse(
        query=query,
        intent=intent,
        answer=draft,
        evidence=evidence,
        claims_verified=True,
        refused_unsupported=False,
    )

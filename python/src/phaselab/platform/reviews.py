"""Phase 7.5: Analyst Review, Manual Correction, and Approval Workflow."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class ReviewStatus(str, Enum):
    AUTOMATED = "AUTOMATED"
    IN_REVIEW = "IN_REVIEW"
    CORRECTED = "CORRECTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class AnalystReviewRecord(BaseModel):
    review_id: str
    match_id: str
    org_id: str
    original_ai_output: dict
    corrected_output: dict | None = None
    status: ReviewStatus = ReviewStatus.AUTOMATED
    analyst_id: str | None = None
    notes: str | None = None
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


def submit_correction_and_approve(
    record: AnalystReviewRecord,
    analyst_id: str,
    corrected_output: dict,
    notes: str | None = None,
) -> AnalystReviewRecord:
    """Preserve original_ai_output while recording analyst correction and approval."""
    return AnalystReviewRecord(
        review_id=record.review_id,
        match_id=record.match_id,
        org_id=record.org_id,
        original_ai_output=record.original_ai_output,
        corrected_output=corrected_output,
        status=ReviewStatus.APPROVED,
        analyst_id=analyst_id,
        notes=notes,
        updated_at=datetime.now(timezone.utc),
    )

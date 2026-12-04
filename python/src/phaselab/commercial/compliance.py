"""Phase 9 Unlock: Versioned Legal Documents & Customer Acceptance Tracking."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class LegalReviewStatus(str, Enum):
    DRAFT_PENDING_LEGAL_REVIEW = "DRAFT_PENDING_LEGAL_REVIEW"
    APPROVED_BY_COUNSEL = "APPROVED_BY_COUNSEL"


class LegalDocument(BaseModel):
    doc_id: str
    title: str
    version: str
    review_status: LegalReviewStatus = LegalReviewStatus.DRAFT_PENDING_LEGAL_REVIEW


class CustomerAcceptanceRecord(BaseModel):
    org_id: str
    user_id: str
    doc_id: str
    doc_version: str
    accepted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    withdrawn: bool = False


class ComplianceManager:
    def __init__(self) -> None:
        self.documents: dict[str, LegalDocument] = {}
        self.acceptances: list[CustomerAcceptanceRecord] = []

    def register_document(self, doc_id: str, title: str, version: str) -> LegalDocument:
        doc = LegalDocument(doc_id=doc_id, title=title, version=version)
        self.documents[doc_id] = doc
        return doc

    def record_acceptance(self, org_id: str, user_id: str, doc_id: str) -> CustomerAcceptanceRecord:
        doc = self.documents[doc_id]
        rec = CustomerAcceptanceRecord(org_id=org_id, user_id=user_id, doc_id=doc_id, doc_version=doc.version)
        self.acceptances.append(rec)
        return rec

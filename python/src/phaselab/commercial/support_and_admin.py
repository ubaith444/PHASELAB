"""Phase 9.9 & 9.10: Support Tickets & Deterministic Commercial Analytics (MRR/ARR/ARPA)."""

from __future__ import annotations

import uuid
from enum import Enum

from pydantic import BaseModel


class TicketSeverity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class SupportTicket(BaseModel):
    ticket_id: str
    org_id: str
    subject: str
    severity: TicketSeverity
    status: str = "OPEN"


def compute_commercial_kpis(active_monthly_revenues_inr: list[float], churned_accounts: int, total_start_accounts: int) -> dict[str, float]:
    mrr = sum(active_monthly_revenues_inr)
    arr = mrr * 12.0
    arpa = mrr / len(active_monthly_revenues_inr) if active_monthly_revenues_inr else 0.0
    churn_rate = churned_accounts / total_start_accounts if total_start_accounts > 0 else 0.0
    return {"mrr_inr": mrr, "arr_inr": arr, "arpa_inr": arpa, "churn_rate": churn_rate}

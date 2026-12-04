"""Phase 9.1 & 9.2: Multi-tenant SaaS entitlements, plans, and subscription lifecycle."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from enum import Enum

from pydantic import BaseModel, Field


class PlanTier(str, Enum):
    ACADEMY = "ACADEMY"
    CLUB = "CLUB"
    ENTERPRISE = "ENTERPRISE"


class BillingCycle(str, Enum):
    MONTHLY = "MONTHLY"
    ANNUAL = "ANNUAL"


class SubscriptionStatus(str, Enum):
    TRIALING = "TRIALING"
    ACTIVE = "ACTIVE"
    PAST_DUE = "PAST_DUE"
    CANCELLED = "CANCELLED"


class PlanConfig(BaseModel):
    tier: PlanTier
    monthly_price_inr: float = Field(ge=0.0)
    annual_price_inr: float = Field(ge=0.0)
    max_matches_per_month: int = Field(ge=1)
    max_users: int = Field(ge=1)
    features: set[str] = Field(default_factory=set)


DEFAULT_PLANS: dict[PlanTier, PlanConfig] = {
    PlanTier.ACADEMY: PlanConfig(
        tier=PlanTier.ACADEMY,
        monthly_price_inr=4999.0,
        annual_price_inr=49990.0,
        max_matches_per_month=10,
        max_users=10,
        features={"tracking", "team_classification", "physical_metrics"},
    ),
    PlanTier.CLUB: PlanConfig(
        tier=PlanTier.CLUB,
        monthly_price_inr=19999.0,
        annual_price_inr=199990.0,
        max_matches_per_month=50,
        max_users=30,
        features={"tracking", "team_classification", "physical_metrics", "tactical_ai", "scouting"},
    ),
    PlanTier.ENTERPRISE: PlanConfig(
        tier=PlanTier.ENTERPRISE,
        monthly_price_inr=79999.0,
        annual_price_inr=799990.0,
        max_matches_per_month=500,
        max_users=200,
        features={"tracking", "team_classification", "physical_metrics", "tactical_ai", "scouting", "partner_api", "private_deploy"},
    ),
}


class SubscriptionRecord(BaseModel):
    subscription_id: str
    org_id: str
    tier: PlanTier
    cycle: BillingCycle
    status: SubscriptionStatus
    current_period_end: datetime
    grace_period_days: int = 7


class SubscriptionManager:
    def __init__(self, plans: dict[PlanTier, PlanConfig] | None = None) -> None:
        self.plans = plans or DEFAULT_PLANS
        self._subs: dict[str, SubscriptionRecord] = {}

    def create_subscription(
        self,
        org_id: str,
        tier: PlanTier,
        cycle: BillingCycle = BillingCycle.MONTHLY,
        trial_days: int = 14,
    ) -> SubscriptionRecord:
        now = datetime.now(timezone.utc)
        sub = SubscriptionRecord(
            subscription_id=f"sub_{uuid.uuid4().hex[:10]}",
            org_id=org_id,
            tier=tier,
            cycle=cycle,
            status=SubscriptionStatus.TRIALING if trial_days > 0 else SubscriptionStatus.ACTIVE,
            current_period_end=now + timedelta(days=trial_days if trial_days > 0 else (30 if cycle == BillingCycle.MONTHLY else 365)),
        )
        self._subs[org_id] = sub
        return sub

    def has_entitlement(self, org_id: str, feature: str) -> bool:
        sub = self._subs.get(org_id)
        if sub is None or sub.status == SubscriptionStatus.CANCELLED:
            return False
        return feature in self.plans[sub.tier].features

    def upgrade_plan(self, org_id: str, new_tier: PlanTier) -> SubscriptionRecord:
        sub = self._subs[org_id]
        sub.tier = new_tier
        sub.status = SubscriptionStatus.ACTIVE
        return sub

    def cancel_subscription(self, org_id: str) -> SubscriptionRecord:
        sub = self._subs[org_id]
        sub.status = SubscriptionStatus.CANCELLED
        return sub

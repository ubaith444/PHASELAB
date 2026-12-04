"""Phase 9.1-9.2 Subscription & Entitlement tests."""

from phaselab.commercial.subscriptions import BillingCycle, PlanTier, SubscriptionManager, SubscriptionStatus


def test_subscription_lifecycle_and_entitlements() -> None:
    mgr = SubscriptionManager()
    sub = mgr.create_subscription("org_1", PlanTier.ACADEMY, BillingCycle.MONTHLY, trial_days=14)
    assert sub.status == SubscriptionStatus.TRIALING
    assert mgr.has_entitlement("org_1", "tracking") is True
    assert mgr.has_entitlement("org_1", "partner_api") is False

    mgr.upgrade_plan("org_1", PlanTier.ENTERPRISE)
    assert mgr.has_entitlement("org_1", "partner_api") is True

    mgr.cancel_subscription("org_1")
    assert mgr.has_entitlement("org_1", "tracking") is False

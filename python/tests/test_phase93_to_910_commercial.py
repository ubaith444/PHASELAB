"""Phase 9.3-9.10 Commercialisation tests."""

import hashlib
import hmac

from phaselab.commercial.billing import BillingService, verify_webhook_signature
from phaselab.commercial.metering import UsageMeter
from phaselab.commercial.partner_and_onboarding import PartnerKeyManager
from phaselab.commercial.support_and_admin import compute_commercial_kpis


def test_billing_metering_partner_api_and_kpis() -> None:
    # 9.3 Webhook & Idempotent GST Invoice
    secret = "whsec_test"
    payload = b'{"event":"payment.captured"}'
    sig = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    assert verify_webhook_signature(payload, sig, secret) is True
    assert verify_webhook_signature(payload, "bad", secret) is False

    billing = BillingService()
    inv1 = billing.process_payment_idempotent("org_1", 10000.0, "idem_pay_1")
    inv2 = billing.process_payment_idempotent("org_1", 10000.0, "idem_pay_1")
    assert inv1.invoice_id == inv2.invoice_id
    assert inv1.gst_amount_inr == 1800.0 and inv1.total_inr == 11800.0

    # 9.6 Usage metering
    meter = UsageMeter()
    meter.record_usage("org_1", "matches_processed", 5)
    assert meter.check_quota("org_1", "matches_processed", 10) is True
    meter.record_usage("org_1", "matches_processed", 5)
    assert meter.check_quota("org_1", "matches_processed", 10) is False

    # 9.7 Partner API Keys
    km = PartnerKeyManager()
    raw_key, _ = km.issue_key("org_1", {"read:matches"})
    assert km.verify_key(raw_key, "read:matches") is not None
    assert km.verify_key(raw_key, "write:matches") is None

    # 9.10 Commercial KPIs
    kpis = compute_commercial_kpis([5000.0, 20000.0], churned_accounts=1, total_start_accounts=10)
    assert kpis["mrr_inr"] == 25000.0 and kpis["arr_inr"] == 300000.0 and kpis["churn_rate"] == 0.1

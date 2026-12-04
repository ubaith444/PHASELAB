"""Phase 9 External Dependency Unlock tests (Razorpay, Stripe, Email, Legal)."""

import hashlib
import hmac

from phaselab.commercial.compliance import ComplianceManager, LegalReviewStatus
from phaselab.commercial.email_service import EmailTemplate, TransactionalEmailService
from phaselab.commercial.payment_gateways import RazorpayAdapter, StripeAdapter


def test_razorpay_and_stripe_sandbox_adapters() -> None:
    rzp = RazorpayAdapter(key_id="rzp_test_1", key_secret="rzp_sec", webhook_secret="rzp_wh")
    order = rzp.create_order(499900, "INR")
    assert order.provider == "razorpay" and order.environment == "sandbox"
    pay_sig = hmac.new(b"rzp_sec", f"{order.order_id}|pay_123".encode(), hashlib.sha256).hexdigest()
    assert rzp.verify_payment_signature(order.order_id, "pay_123", pay_sig) is True
    assert rzp.verify_payment_signature(order.order_id, "pay_123", "bad") is False

    stripe = StripeAdapter(api_key="sk_test_1", webhook_secret="whsec_1")
    payload = b'{"type":"checkout.session.completed"}'
    v1 = hmac.new(b"whsec_1", b"1700000000." + payload, hashlib.sha256).hexdigest()
    assert stripe.verify_webhook(payload, f"t=1700000000,v1={v1}") is True
    assert stripe.verify_webhook(payload, "t=1700000000,v1=invalid") is False


def test_transactional_email_and_legal_compliance() -> None:
    email_svc = TransactionalEmailService()
    msg = email_svc.render("user@club.com", EmailTemplate.WELCOME, {"org": "Chennaiyin"}, "idem_email_1")
    assert email_svc.send_idempotent(msg) is True
    assert email_svc.send_idempotent(msg) is False  # duplicate suppressed
    assert len(email_svc.outbox) == 1

    comp = ComplianceManager()
    doc = comp.register_document("tos", "Terms of Service", "1.0.0")
    assert doc.review_status == LegalReviewStatus.DRAFT_PENDING_LEGAL_REVIEW
    acc = comp.record_acceptance("org_1", "u1", "tos")
    assert acc.doc_version == "1.0.0"

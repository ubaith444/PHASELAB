"""Phase 9 Unlock: Provider-independent Payment Gateway abstraction (Razorpay & Stripe)."""

from __future__ import annotations

import hashlib
import hmac
import os
import uuid
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class GatewayOrder:
    provider: str
    order_id: str
    amount_minor: int
    currency: str
    environment: str


class PaymentGateway(Protocol):
    def create_order(self, amount_minor: int, currency: str, receipt: str) -> GatewayOrder: ...
    def verify_webhook(self, payload: bytes, signature: str) -> bool: ...
    def refund(self, payment_id: str, amount_minor: int) -> dict: ...


class RazorpayAdapter:
    """Razorpay adapter (sandbox/prod via env vars, never hardcoding secrets)."""

    def __init__(self, key_id: str | None = None, key_secret: str | None = None, webhook_secret: str | None = None, env: str = "sandbox") -> None:
        self.key_id = key_id or os.getenv("RAZORPAY_KEY_ID", "")
        self.key_secret = key_secret or os.getenv("RAZORPAY_KEY_SECRET", "")
        self.webhook_secret = webhook_secret or os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
        self.env = env

    def create_order(self, amount_minor: int, currency: str = "INR", receipt: str = "rcpt_1") -> GatewayOrder:
        return GatewayOrder("razorpay", f"order_{uuid.uuid4().hex[:12]}", amount_minor, currency, self.env)

    def verify_payment_signature(self, order_id: str, payment_id: str, signature: str) -> bool:
        expected = hmac.new(self.key_secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        expected = hmac.new(self.webhook_secret.encode(), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    def refund(self, payment_id: str, amount_minor: int) -> dict:
        return {"provider": "razorpay", "refund_id": f"rfnd_{uuid.uuid4().hex[:10]}", "payment_id": payment_id, "amount_minor": amount_minor, "status": "processed"}


class StripeAdapter:
    """Stripe adapter (sandbox/prod via env vars)."""

    def __init__(self, api_key: str | None = None, webhook_secret: str | None = None, env: str = "sandbox") -> None:
        self.api_key = api_key or os.getenv("STRIPE_SECRET_KEY", "")
        self.webhook_secret = webhook_secret or os.getenv("STRIPE_WEBHOOK_SECRET", "")
        self.env = env

    def create_order(self, amount_minor: int, currency: str = "USD", receipt: str = "rcpt_1") -> GatewayOrder:
        return GatewayOrder("stripe", f"cs_{uuid.uuid4().hex[:12]}", amount_minor, currency, self.env)

    def verify_webhook(self, payload: bytes, signature: str) -> bool:
        # Expects "t=<ts>,v1=<hex>"
        parts = dict(p.split("=", 1) for p in signature.split(",") if "=" in p)
        ts, v1 = parts.get("t", ""), parts.get("v1", "")
        if not ts or not v1:
            return False
        signed = f"{ts}.".encode() + payload
        expected = hmac.new(self.webhook_secret.encode(), signed, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, v1)

    def refund(self, payment_id: str, amount_minor: int) -> dict:
        return {"provider": "stripe", "refund_id": f"re_{uuid.uuid4().hex[:10]}", "payment_id": payment_id, "amount_minor": amount_minor, "status": "succeeded"}

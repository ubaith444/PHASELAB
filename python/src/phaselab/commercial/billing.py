"""Phase 9.3: Payment, Webhook Verification, Idempotency, and GST Invoicing."""

from __future__ import annotations

import hashlib
import hmac
import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field


class InvoiceRecord(BaseModel):
    invoice_id: str
    org_id: str
    subtotal_inr: float = Field(ge=0.0)
    gst_rate: float = 0.18
    gst_amount_inr: float = Field(ge=0.0)
    total_inr: float = Field(ge=0.0)
    payment_id: str
    status: str = "PAID"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


def verify_webhook_signature(payload_bytes: bytes, signature_hex: str, webhook_secret: str) -> bool:
    """Verify HMAC-SHA256 webhook signature (Razorpay/Stripe style)."""
    expected = hmac.new(webhook_secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_hex)


class BillingService:
    def __init__(self) -> None:
        self._processed_keys: set[str] = set()
        self.invoices: dict[str, InvoiceRecord] = {}

    def process_payment_idempotent(
        self,
        org_id: str,
        subtotal_inr: float,
        idempotency_key: str,
        gst_rate: float = 0.18,
    ) -> InvoiceRecord:
        if idempotency_key in self._processed_keys:
            return self.invoices[idempotency_key]
        gst_amt = round(subtotal_inr * gst_rate, 2)
        inv = InvoiceRecord(
            invoice_id=f"inv_{uuid.uuid4().hex[:10]}",
            org_id=org_id,
            subtotal_inr=subtotal_inr,
            gst_rate=gst_rate,
            gst_amount_inr=gst_amt,
            total_inr=round(subtotal_inr + gst_amt, 2),
            payment_id=f"pay_{uuid.uuid4().hex[:10]}",
        )
        self._processed_keys.add(idempotency_key)
        self.invoices[idempotency_key] = inv
        return inv

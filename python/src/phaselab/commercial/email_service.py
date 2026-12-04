"""Phase 9 Unlock: Provider-independent Transactional Email Infrastructure."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EmailTemplate(str, Enum):
    ACCOUNT_VERIFICATION = "ACCOUNT_VERIFICATION"
    WELCOME = "WELCOME"
    PASSWORD_RESET = "PASSWORD_RESET"
    USER_INVITATION = "USER_INVITATION"
    ORG_ONBOARDING = "ORG_ONBOARDING"
    SUBSCRIPTION_CONFIRMATION = "SUBSCRIPTION_CONFIRMATION"
    PAYMENT_SUCCESS = "PAYMENT_SUCCESS"
    PAYMENT_FAILURE = "PAYMENT_FAILURE"
    INVOICE_NOTIFICATION = "INVOICE_NOTIFICATION"
    SUBSCRIPTION_RENEWAL = "SUBSCRIPTION_RENEWAL"
    SUBSCRIPTION_CANCELLATION = "SUBSCRIPTION_CANCELLATION"
    USAGE_LIMIT_ALERT = "USAGE_LIMIT_ALERT"
    SECURITY_NOTIFICATION = "SECURITY_NOTIFICATION"
    SUPPORT_TICKET_UPDATE = "SUPPORT_TICKET_UPDATE"


@dataclass
class EmailMessage:
    to_email: str
    template: EmailTemplate
    subject: str
    html_body: str
    text_body: str
    idempotency_key: str


class TransactionalEmailService:
    """Idempotent transactional email service with sandbox delivery & retry tracking."""

    def __init__(self) -> None:
        self._sent_keys: set[str] = set()
        self.outbox: list[EmailMessage] = []

    def render(self, to_email: str, template: EmailTemplate, context: dict[str, str], idempotency_key: str) -> EmailMessage:
        subject = f"[PHASELAB] {template.value.replace('_', ' ').title()}"
        details = ", ".join(f"{k}={v}" for k, v in sorted(context.items()))
        text_body = f"{subject}: {details}"
        html_body = f"<html><body><h2>{subject}</h2><p>{details}</p></body></html>"
        return EmailMessage(to_email, template, subject, html_body, text_body, idempotency_key)

    def send_idempotent(self, msg: EmailMessage) -> bool:
        if msg.idempotency_key in self._sent_keys:
            return False  # duplicate suppressed
        self._sent_keys.add(msg.idempotency_key)
        self.outbox.append(msg)
        return True

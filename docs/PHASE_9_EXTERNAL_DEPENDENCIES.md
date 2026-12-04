# PHASELAB — Phase 9 External Dependency Register

| Category | Dependency | Status | Required Action |
| :--- | :--- | :--- | :--- |
| **Razorpay** | `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | `BLOCKED — EXTERNAL DEPENDENCY` | Supply live merchant keys in `.env` |
| **Stripe** | `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` | `BLOCKED — EXTERNAL DEPENDENCY` | Supply live Stripe keys in `.env` |
| **Email** | SMTP/API credentials, verified domain, SPF/DKIM/DMARC | `BLOCKED — EXTERNAL DEPENDENCY` | Configure DNS & SMTP env vars |
| **Legal** | ToS, Privacy Policy, DPA, Enterprise SLA, AGPL-3.0 (`yolo11n.pt`) | `DRAFT / PENDING LEGAL REVIEW` | Qualified legal counsel sign-off |

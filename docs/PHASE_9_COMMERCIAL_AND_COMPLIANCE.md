# PHASELAB — Phase 9: Enterprise Deployment, Compliance & SLAs

## 1. Supported Deployment Models (9.4)
- **Cloud-Hosted Multi-Tenant**: Shared FastAPI/PostgreSQL/Redis with strict `org_id` isolation.
- **Private Enterprise / On-Premise**: Dedicated Docker Compose (`Dockerfile.api`, `Dockerfile.worker`, PostgreSQL 16, Redis 7) with customer-managed secrets.

## 2. Legal, Licensing & Compliance Checklist (9.8)
> [!IMPORTANT]
> Legal documents (Terms of Service, Privacy Policy, DPA, Enterprise SLA) require qualified legal counsel review before commercial launch.

- **Payment Security**: Raw card data is never stored; webhooks use HMAC-SHA256 verification; 18% GST is itemized on invoices.
- **Model Licensing**: `yolo11n.pt` (AGPL-3.0) requires Ultralytics Enterprise licensing for proprietary commercial SaaS distribution.
- **Footage Rights**: Customers must warrant usage rights for uploaded match footage.

## 3. Support & Realistic SLAs (9.9)
- **Initial Best-Effort / Business-Hours SLA**: P1 Critical response `< 4h`, P2 High `< 1 business day`.

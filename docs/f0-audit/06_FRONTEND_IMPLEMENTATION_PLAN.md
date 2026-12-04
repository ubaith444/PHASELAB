# 06. Frontend Implementation Plan (F1–F13 Roadmap)

## Design Direction (per `design-taste-frontend` / `tasteskill 2.5.1`)
- **Reference Skill:** `C:\Users\ubait\.gemini\config\skills\design-taste-frontend\SKILL.md` (installed).
- **Direction:** Light-first professional football intelligence interface, strong visual hierarchy, functional information density, responsive desktop/tablet layouts, real product UI & charts, quiet micro-interactions (`data-enter` hero, 2px card lift), zero generic AI templates or purple-black gradients.

## Dependency-Ordered Roadmap

| Phase | Module | Pre-Requisite Backend Gate | Acceptance Criteria |
|---|---|---|---|
| **F0.5 (Gate)** | Backend Hardening | — | Postgres + Redis running; SQLAlchemy wired; `/login`, `/refresh`, `/me`, `CORSMiddleware`, multipart upload, Match CRUD live. |
| **F1** | Design System & App Shell | F0.5 | Light-first tokens, layout shell, navigation, error/loading states (`apps/web`). |
| **F2** | Authentication & Session | `/login`, `/refresh`, `/me` | Login form, JWT/cookie session handling, RBAC route guards. |
| **F3** | Dashboard | `/api/v1/dashboard/summary` | Live system status, recent matches, active job counts. |
| **F4** | Matches Management | `/api/v1/matches` CRUD | Create, list, filter, and inspect match metadata. |
| **F5** | Video Upload & Processing | `/videos/upload`, `/processing-jobs`, Worker | Multipart upload, real-time job progress polling, cancel/retry. |
| **F6** | Video Analysis Workspace | `/artifacts/{id}/download` (Range) | Synchronized video player + bounding box/track overlay. |
| **F7** | Player Intelligence | Player & Tracking APIs | Player profiles, movement metrics, track inspection. |
| **F8** | Team Intelligence | Team Analytics APIs | Team classification, possession, shape summaries. |
| **F9** | Tactical Intelligence | Spatial/Tactical APIs | 2D pitch view, passing/spatial visualizations. |
| **F10** | Reports | `/api/v1/reports` | Generate, preview, and export match reports. |
| **F11** | AI Assistant | `/api/v1/assistant/query` | Evidence-backed natural-language match queries. |
| **F12** | Administration | `/api/v1/admin/*` | User, role (`ADMIN`/`ANALYST`/`VIEWER`), and org settings. |
| **F13** | E2E Verification & Polish | All APIs | Playwright/browser E2E suite, accessibility & performance gate. |

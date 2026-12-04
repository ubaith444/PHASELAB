# PHASELAB Application Shell (`apps/web/src/components/layout/AppShell.tsx`)

## Navigation & Layout
- **Navigation Config:** Centralized in `apps/web/src/config/navigation.ts` (`Dashboard`, `Matches`, `Video Analysis`, `Players`, `Teams`, `Tactical Analysis`, `Reports`, `Settings`).
- **Responsive Behaviour:**
  - **Desktop (`md+`):** Collapsible sidebar (`w-60` expanded / `w-16` collapsed) + header with dynamic breadcrumbs.
  - **Mobile (`<md`):** Drawer-based navigation triggered by the header `Menu` button.
- **Page Header:** `PageHeader` in `apps/web/src/components/layout/PageHeader.tsx` provides consistent title, description, and action slot.

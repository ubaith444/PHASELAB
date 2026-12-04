export interface NavItem {
  id: string;
  label: string;
  href: string;
  section: "workspace" | "intelligence" | "system";
}

export const navigationItems: readonly NavItem[] = [
  { id: "dashboard", label: "Dashboard", href: "/dashboard", section: "workspace" },
  { id: "matches", label: "Matches", href: "/matches", section: "workspace" },
  { id: "video-analysis", label: "Video Analysis", href: "/video-analysis", section: "workspace" },
  { id: "players", label: "Players", href: "/players", section: "intelligence" },
  { id: "teams", label: "Teams", href: "/teams", section: "intelligence" },
  { id: "tactical", label: "Tactical Analysis", href: "/tactical", section: "intelligence" },
  { id: "reports", label: "Reports", href: "/reports", section: "intelligence" },
  { id: "settings", label: "Settings", href: "/settings", section: "system" },
] as const;

export function isNavItemActive(pathname: string, href: string): boolean {
  if (href === "/dashboard") {
    return pathname === "/dashboard";
  }
  return pathname === href || pathname.startsWith(`${href}/`);
}

export interface BreadcrumbItem {
  label: string;
  href: string;
}

export function buildBreadcrumbs(pathname: string): BreadcrumbItem[] {
  const segments = pathname.split("/").filter(Boolean);
  if (segments.length === 0) {
    return [{ label: "Dashboard", href: "/dashboard" }];
  }

  return segments.map((segment, index) => {
    const href = `/${segments.slice(0, index + 1).join("/")}`;
    const matched = navigationItems.find((item) => item.href === href);
    const label =
      matched?.label ??
      segment
        .replace(/-/g, " ")
        .replace(/\b\w/g, (char) => char.toUpperCase());
    return { label, href };
  });
}

import { describe, expect, it } from "vitest";
import { buildBreadcrumbs, isNavItemActive } from "@/config/navigation";

describe("navigation helpers", () => {
  it("detects active routes accurately", () => {
    expect(isNavItemActive("/dashboard", "/dashboard")).toBe(true);
    expect(isNavItemActive("/matches/123", "/matches")).toBe(true);
    expect(isNavItemActive("/players", "/matches")).toBe(false);
  });

  it("builds breadcrumbs from pathname", () => {
    expect(buildBreadcrumbs("/dashboard")).toEqual([
      { label: "Dashboard", href: "/dashboard" },
    ]);
    expect(buildBreadcrumbs("/video-analysis/job-1")).toEqual([
      { label: "Video Analysis", href: "/video-analysis" },
      { label: "Job 1", href: "/video-analysis/job-1" },
    ]);
  });
});

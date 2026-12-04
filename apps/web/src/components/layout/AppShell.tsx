"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { BrandMark } from "@/components/BrandMark";
import { Avatar } from "@/components/ui/Primitives";
import {
  buildBreadcrumbs,
  isNavItemActive,
  navigationItems,
} from "@/config/navigation";
import { cn } from "@/lib/utils/cn";

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname() || "/dashboard";
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const breadcrumbs = buildBreadcrumbs(pathname);

  const renderNav = (onNavigate?: () => void) => (
    <nav aria-label="Primary navigation" className="flex flex-1 flex-col gap-1">
      {navigationItems.map((item) => {
        const active = isNavItemActive(pathname, item.href);
        return (
          <Link
            key={item.id}
            href={item.href}
            onClick={onNavigate}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-accent",
              active
                ? "bg-surface-muted text-foreground"
                : "text-foreground-muted hover:bg-surface-muted/60 hover:text-foreground"
            )}
          >
            <span className={cn(collapsed ? "sr-only" : "truncate")}>
              {item.label}
            </span>
            {collapsed ? (
              <span aria-hidden="true" className="text-xs font-mono">
                {item.label.slice(0, 2).toUpperCase()}
              </span>
            ) : null}
          </Link>
        );
      })}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden flex-col border-r border-border bg-surface py-4 transition-all md:flex",
          collapsed ? "w-16 px-2" : "w-60 px-4"
        )}
      >
        <div className="mb-6 flex items-center justify-between px-1">
          <BrandMark href="/dashboard" compact={collapsed} />
          <button
            type="button"
            onClick={() => setCollapsed((prev) => !prev)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="rounded-md p-1.5 text-xs font-mono text-foreground-muted hover:bg-surface-muted hover:text-foreground"
          >
            {collapsed ? ">>" : "<<"}
          </button>
        </div>
        {renderNav()}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-slate-900/30"
            aria-hidden="true"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 flex w-64 flex-col border-r border-border bg-surface px-4 py-4">
            <div className="mb-6 flex items-center justify-between">
              <BrandMark href="/dashboard" />
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation menu"
                className="rounded-md px-2 py-1 text-sm text-foreground-muted hover:bg-surface-muted"
              >
                Close
              </button>
            </div>
            {renderNav(() => setMobileOpen(false))}
          </aside>
        </div>
      ) : null}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-border bg-surface px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-md border border-border px-2.5 py-1.5 text-xs font-medium text-foreground md:hidden"
            >
              Menu
            </button>
            <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-sm">
              {breadcrumbs.map((crumb, index) => (
                <span key={crumb.href} className="flex items-center gap-1.5">
                  {index > 0 ? (
                    <span className="text-foreground-muted">/</span>
                  ) : null}
                  <Link
                    href={crumb.href}
                    className={cn(
                      index === breadcrumbs.length - 1
                        ? "font-medium text-foreground"
                        : "text-foreground-muted hover:text-foreground"
                    )}
                  >
                    {crumb.label}
                  </Link>
                </span>
              ))}
            </nav>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden text-xs font-mono text-foreground-muted sm:inline">
              Workspace
            </span>
            <Avatar name="PHASELAB User" />
          </div>
        </header>
        <main className="flex-1 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
}

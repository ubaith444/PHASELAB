export const designTokens = {
  colors: {
    background: "var(--background)",
    surface: "var(--surface)",
    surfaceMuted: "var(--surface-muted)",
    foreground: "var(--foreground)",
    foregroundMuted: "var(--foreground-muted)",
    border: "var(--border)",
    accent: "var(--accent)",
    accentForeground: "var(--accent-foreground)",
  },
  spacing: {
    sidebarWidth: "15rem",
    sidebarCollapsedWidth: "4rem",
    headerHeight: "3.5rem",
    pagePadding: "1.5rem",
  },
  typography: {
    sans: "var(--font-sans)",
    mono: "var(--font-mono)",
    tabular: "tabular-nums",
  },
} as const;

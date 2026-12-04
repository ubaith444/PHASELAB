import Link from "next/link";

export default function NotFound() {
  return (
    <main className="min-h-screen flex items-center justify-center bg-background px-6 py-12">
      <div className="w-full max-w-md rounded-lg border border-border bg-surface p-6 shadow-sm">
        <p className="text-xs font-mono uppercase tracking-wider text-foreground-muted">
          404
        </p>
        <h1 className="mt-2 text-lg font-semibold text-foreground">
          Page not found
        </h1>
        <p className="mt-2 text-sm text-foreground-muted">
          The requested route does not exist in this PHASELAB workspace.
        </p>
        <Link
          href="/"
          className="mt-5 inline-flex items-center rounded-md bg-accent px-4 py-2 text-sm font-medium text-accent-foreground hover:opacity-90 transition-opacity"
        >
          Return home
        </Link>
      </div>
    </main>
  );
}

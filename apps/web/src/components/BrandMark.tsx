import Link from "next/link";

interface BrandMarkProps {
  href?: string;
  compact?: boolean;
}

export function BrandMark({ href = "/", compact = false }: BrandMarkProps) {
  return (
    <Link
      href={href}
      className="inline-flex items-center gap-2 font-semibold tracking-tight text-slate-900 dark:text-slate-100"
    >
      <span className="text-base sm:text-lg">
        {compact ? "PL" : "PHASELAB"}
      </span>
    </Link>
  );
}

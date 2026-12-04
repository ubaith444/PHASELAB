import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/AppShell";

export default function TacticalLayout({ children }: { children: ReactNode }) {
  return <AppShell>{children}</AppShell>;
}

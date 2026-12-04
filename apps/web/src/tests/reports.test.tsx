import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import ReportsPage from "@/app/reports/page";
import { AuthProvider } from "@/lib/auth/context";

describe("ReportsPage", () => {
  it("renders honest unavailable states without fake reports or AI responses", () => {
    render(
      <AuthProvider>
        <ReportsPage />
      </AuthProvider>
    );

    expect(screen.getByText("Reports & AI Assistant")).toBeTruthy();
    expect(screen.getByText("Reports & AI Assistant Backend Endpoints Missing")).toBeTruthy();
    expect(screen.getByText("Analytical Reports Unavailable")).toBeTruthy();
    expect(screen.getByText("PHASELAB AI Assistant Unavailable")).toBeTruthy();
  });
});

import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import SettingsPage from "@/app/settings/page";
import { AuthProvider } from "@/lib/auth/context";

describe("SettingsPage", () => {
  it("renders session state and honest admin backend-blocked state", () => {
    render(
      <AuthProvider>
        <SettingsPage />
      </AuthProvider>
    );

    expect(screen.getByText("Settings & Administration")).toBeTruthy();
    expect(screen.getByText("Current Session")).toBeTruthy();
    expect(screen.getByText("Administration Backend Endpoints Missing")).toBeTruthy();
  });
});

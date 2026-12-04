import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import MatchesPage from "@/app/matches/page";
import { AuthProvider } from "@/lib/auth/context";

describe("MatchesPage", () => {
  it("renders unauthenticated prompt when not signed in", () => {
    render(
      <AuthProvider>
        <MatchesPage />
      </AuthProvider>
    );

    expect(screen.getByText("Matches")).toBeTruthy();
    expect(screen.getByText("Sign in to view matches")).toBeTruthy();
  });
});

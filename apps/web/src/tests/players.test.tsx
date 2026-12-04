import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import PlayersPage from "@/app/players/page";
import { AuthProvider } from "@/lib/auth/context";

describe("PlayersPage", () => {
  it("renders sign-in prompt when unauthenticated", () => {
    render(
      <AuthProvider>
        <PlayersPage />
      </AuthProvider>
    );
    expect(screen.getByText("Player Intelligence")).toBeTruthy();
    expect(screen.getByText("Sign in to view players")).toBeTruthy();
  });
});

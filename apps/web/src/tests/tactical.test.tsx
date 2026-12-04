import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import TacticalPage from "@/app/tactical/page";

describe("TacticalPage", () => {
  it("renders honest unavailable states without synthetic tactical data", () => {
    render(<TacticalPage />);
    expect(screen.getByText("Tactical Intelligence")).toBeTruthy();
    expect(screen.getByText("Tactical & Spatial Backend Endpoints Missing")).toBeTruthy();
    expect(screen.getByText("Formation & Spatial Analysis Unavailable")).toBeTruthy();
    expect(screen.getByText("Heatmaps & Passing Networks Unavailable")).toBeTruthy();
  });
});

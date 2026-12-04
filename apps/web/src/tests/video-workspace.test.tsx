import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { VideoPlayer } from "@/features/video-analysis/VideoPlayer";
import {
  OverlayControls,
  type OverlayLayer,
} from "@/features/video-analysis/OverlayControls";

describe("VideoPlayer", () => {
  it("renders empty state when no video stream is selected", () => {
    render(<VideoPlayer src={null} />);
    expect(screen.getByText("No Video Stream Selected")).toBeTruthy();
  });
});

describe("OverlayControls", () => {
  it("toggles available layers and disables unavailable layers", () => {
    const onToggle = vi.fn();
    const layers: OverlayLayer[] = [
      { id: "p", label: "Player Detections", provenance: "PREDICTED", available: true, enabled: false },
      { id: "t", label: "Tracking Trajectories", provenance: "UNAVAILABLE", available: false, enabled: false },
    ];

    render(<OverlayControls layers={layers} onToggle={onToggle} />);
    const checkboxes = screen.getAllByRole("checkbox") as HTMLInputElement[];
    expect(checkboxes[0]?.disabled).toBe(false);
    expect(checkboxes[1]?.disabled).toBe(true);

    fireEvent.click(checkboxes[0]!);
    expect(onToggle).toHaveBeenCalledWith("p");
  });
});

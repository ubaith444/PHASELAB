"use client";

import { useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Alert, EmptyState } from "@/components/ui/FeedbackAndData";

export interface VideoPlayerProps {
  src: string | null;
  title?: string;
}

function formatTime(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return "00:00";
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

export function VideoPlayer({ src, title = "Match Video" }: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const [playing, setPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [playbackRate, setPlaybackRate] = useState(1);
  const [error, setError] = useState<string | null>(null);

  if (!src) {
    return (
      <EmptyState
        title="No Video Stream Selected"
        description="Select a video artifact from a completed processing job to load playback."
      />
    );
  }

  function togglePlay() {
    const el = videoRef.current;
    if (!el) return;
    if (el.paused) {
      void el.play().catch(() => setError("Browser could not play this video format."));
      setPlaying(true);
    } else {
      el.pause();
      setPlaying(false);
    }
  }

  function seekBy(delta: number) {
    const el = videoRef.current;
    if (!el) return;
    el.currentTime = Math.max(0, Math.min(el.duration || 0, el.currentTime + delta));
  }

  function changeSpeed(rate: number) {
    const el = videoRef.current;
    if (el) el.playbackRate = rate;
    setPlaybackRate(rate);
  }

  return (
    <div className="space-y-3 rounded-lg border border-border bg-surface p-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-foreground">{title}</h3>
        <span className="font-mono text-xs tabular-nums text-foreground-muted">
          {formatTime(currentTime)} / {formatTime(duration)}
        </span>
      </div>

      {error ? (
        <Alert variant="danger" title="Playback Error">
          {error}
        </Alert>
      ) : null}

      <video
        ref={videoRef}
        src={src}
        className="aspect-video w-full rounded-md bg-slate-900"
        onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
        onLoadedMetadata={(e) => setDuration(e.currentTarget.duration)}
        onEnded={() => setPlaying(false)}
        onError={() =>
          setError("Video failed to load. Check codec compatibility or artifact access.")
        }
      />

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Button size="sm" onClick={togglePlay}>
            {playing ? "Pause" : "Play"}
          </Button>
          <Button size="sm" variant="secondary" onClick={() => seekBy(-5)}>
            -5s
          </Button>
          <Button size="sm" variant="secondary" onClick={() => seekBy(5)}>
            +5s
          </Button>
        </div>

        <div className="flex items-center gap-1">
          {[0.5, 1, 1.5, 2].map((rate) => (
            <Button
              key={rate}
              size="sm"
              variant={playbackRate === rate ? "primary" : "ghost"}
              onClick={() => changeSpeed(rate)}
            >
              {rate}x
            </Button>
          ))}
        </div>
      </div>
    </div>
  );
}

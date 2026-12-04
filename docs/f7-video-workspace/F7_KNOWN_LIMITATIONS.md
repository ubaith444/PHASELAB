# F7 Known Limitations

1. **No Range Video Streaming:** `GET /api/v1/artifacts/{artifact_id}/download` returns `FileResponse` without HTTP Range streaming guarantees for large match videos.
2. **No Detection/Tracking Query API:** `delivery/api.py` has no endpoint returning per-frame bounding boxes, ball detections, team classifications, or tracking trajectories.
3. **Browser Codec Constraints:** HTML5 `<video>` playback requires browser-compatible codecs (e.g., H.264/MP4).

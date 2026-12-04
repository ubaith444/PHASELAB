# F8 Analytics Methodology

- Physical distance, speed, and acceleration require calibrated pitch homography and validated frame-rate timestamps (`MEASURED` vs `PREDICTED` vs `INFERRED`).
- Uncalibrated image coordinates must never be converted to physical meters/second.
- Anonymous detection/track IDs must never be presented as persistent player identities.

"""1.5.5 Visual Embeddings: pretrained torchvision backbone with deterministic fallback."""

from __future__ import annotations

import cv2
import numpy as np
import torch
import torch.nn as nn
from torchvision import models


class VisualEmbeddingExtractor:
    """Extracts L2-normalized visual embeddings for torso crops."""

    def __init__(self, use_pretrained: bool = False, device: str = "cpu") -> None:
        self.device = torch.device(device)
        weights = models.MobileNet_V3_Small_Weights.DEFAULT if use_pretrained else None
        backbone = models.mobilenet_v3_small(weights=weights)
        backbone.classifier = nn.Identity()  # type: ignore[assignment]
        backbone.eval()
        self.model = backbone.to(self.device)

    @torch.inference_mode()
    def extract(self, crop_rgb: np.ndarray) -> np.ndarray:
        """Extract L2-normalized 576-d MobileNetV3-Small embedding."""
        resized = cv2.resize(crop_rgb, (64, 64), interpolation=cv2.INTER_LINEAR)
        tensor = torch.from_numpy(resized).permute(2, 0, 1).float() / 255.0
        mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
        std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
        tensor = ((tensor - mean) / std).unsqueeze(0).to(self.device)
        emb = self.model(tensor).squeeze(0).cpu().numpy().astype(np.float32)
        norm = float(np.linalg.norm(emb))
        return emb / norm if norm > 0 else emb

"""Turn raw detections into what the app shows: family, tier, size, outline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import yaml

from core.segmenter import Detection


@dataclass(frozen=True)
class DamageConfig:
    model_version: str
    model_sha256: str | None
    families: dict[str, str]
    auto_conf: dict[str, float | None]
    suggest_conf: float
    small: float
    medium: float

    @classmethod
    def load(cls, path: str | Path) -> DamageConfig:
        raw = yaml.safe_load(Path(path).read_text())
        return cls(
            model_version=raw["model_version"],
            model_sha256=raw.get("model_sha256"),
            families=raw["families"],
            auto_conf=raw["auto_conf"],
            suggest_conf=float(raw["suggest_conf"]),
            small=float(raw["size_levels"]["small"]),
            medium=float(raw["size_levels"]["medium"]),
        )


@dataclass
class Damage:
    id: int
    damage_class: str
    family: str
    confidence: float
    tier: str  # "auto" or "suggested"
    area_fraction: float
    size_level: str
    polygons: list[list[list[float]]]  # normalized [x, y] points, one list per outline


def tier_of(family: str, confidence: float, cfg: DamageConfig) -> str | None:
    auto = cfg.auto_conf.get(family)
    if auto is not None and confidence >= auto:
        return "auto"
    if confidence >= cfg.suggest_conf:
        return "suggested"
    return None


def size_level(area_fraction: float, cfg: DamageConfig) -> str:
    if area_fraction < cfg.small:
        return "small"
    if area_fraction < cfg.medium:
        return "medium"
    return "large"


def mask_polygons(mask: np.ndarray, min_area_px: int = 16) -> list[list[list[float]]]:
    h, w = mask.shape
    contours, _ = cv2.findContours(
        mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    polygons = []
    for contour in contours:
        if cv2.contourArea(contour) < min_area_px:
            continue
        approx = cv2.approxPolyDP(contour, 0.002 * cv2.arcLength(contour, True), True)
        if len(approx) < 3:
            continue
        polygons.append(
            [[round(float(x) / w, 4), round(float(y) / h, 4)] for x, y in approx[:, 0]]
        )
    return polygons


def to_damages(detections: list[Detection], cfg: DamageConfig) -> list[Damage]:
    damages = []
    for det in sorted(detections, key=lambda d: -d.confidence):
        family = cfg.families.get(det.class_name)
        if family is None:
            continue
        tier = tier_of(family, det.confidence, cfg)
        if tier is None:
            continue
        polygons = mask_polygons(det.mask)
        if not polygons:
            continue
        fraction = float(det.mask.mean())
        damages.append(
            Damage(
                id=len(damages),
                damage_class=det.class_name,
                family=family,
                confidence=round(det.confidence, 3),
                tier=tier,
                area_fraction=round(fraction, 4),
                size_level=size_level(fraction, cfg),
                polygons=polygons,
            )
        )
    return damages

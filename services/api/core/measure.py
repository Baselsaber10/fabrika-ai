"""Turn raw detections into what the app shows: family, tier, size, outline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml
from contourpy import LineType, contour_generator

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


def simplify(points: np.ndarray, tolerance: float) -> np.ndarray:
    """Ramer-Douglas-Peucker: drop points closer than tolerance to the outline."""
    if len(points) < 3:
        return points
    start, end = points[0], points[-1]
    seg = end - start
    norm = np.hypot(*seg)
    if norm == 0:
        dist = np.hypot(*(points - start).T)
    else:
        dist = (
            np.abs(
                seg[0] * (points[:, 1] - start[1]) - seg[1] * (points[:, 0] - start[0])
            )
            / norm
        )
    i = int(np.argmax(dist))
    if dist[i] <= tolerance:
        return np.array([start, end])
    left = simplify(points[: i + 1], tolerance)
    return np.vstack([left[:-1], simplify(points[i:], tolerance)])


def polygon_area(points: np.ndarray) -> float:
    x, y = points[:, 0], points[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))))


def mask_polygons(mask: np.ndarray, min_area_px: float = 16) -> list[list[list[float]]]:
    """Outlines of the mask as normalized [x, y] polygons (holes included)."""
    h, w = mask.shape
    padded = np.pad(mask.astype(np.float32), 1)  # closes outlines at the border
    lines = contour_generator(z=padded, line_type=LineType.Separate).lines(0.5)
    polygons = []
    for line in lines:
        points = line - 1.0  # undo the padding; points are (x, y) in pixels
        if len(points) < 4 or polygon_area(points) < min_area_px:
            continue
        perimeter = float(np.sum(np.hypot(*np.diff(points, axis=0).T)))
        ring = simplify(points[:-1], max(0.5, 0.002 * perimeter))
        if len(ring) < 3:
            continue
        polygons.append(
            [
                [
                    round(float(np.clip(x, 0, w)) / w, 4),
                    round(float(np.clip(y, 0, h)) / h, 4),
                ]
                for x, y in ring
            ]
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

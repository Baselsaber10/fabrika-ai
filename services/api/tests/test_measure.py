from pathlib import Path

import numpy as np

from core.measure import DamageConfig, mask_polygons, size_level, tier_of, to_damages
from tests.conftest import fake_segment

CFG = DamageConfig.load(
    Path(__file__).resolve().parents[1] / "config/damage_model.yaml"
)


def test_tiers_follow_family_thresholds():
    assert tier_of("glass", 0.2, CFG) == "auto"
    assert tier_of("paint", 0.5, CFG) == "suggested"
    assert tier_of("corrosion", 0.99, CFG) == "suggested"  # never automatic
    assert tier_of("panel", 0.1, CFG) is None


def test_size_levels():
    assert [size_level(f, CFG) for f in (0.01, 0.05, 0.2)] == [
        "small",
        "medium",
        "large",
    ]


def test_polygons_are_normalized_outlines():
    mask = np.zeros((100, 200), bool)
    mask[10:50, 20:120] = True
    (poly,) = mask_polygons(mask)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    assert min(xs) == 0.1 and max(xs) == 0.595 and min(ys) == 0.1 and max(ys) == 0.49


def test_to_damages_drops_weak_detections_and_measures_the_rest():
    damages = to_damages(fake_segment(np.zeros((600, 800, 3), np.uint8)), CFG)
    assert [(d.damage_class, d.tier, d.size_level) for d in damages] == [
        ("dent", "auto", "medium"),
        ("scratch", "suggested", "small"),
    ]
    assert damages[0].area_fraction == 0.05

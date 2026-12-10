import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from prepare_vehide import (  # noqa: E402
    group_id,
    group_split,
    load_class_map,
    polygon_area,
    to_yolo_line,
)

MAPPING = Path(__file__).resolve().parents[1] / "configs" / "class_mapping.yaml"


def test_group_id_uses_date_time_prefix():
    assert group_id("01012020_172204image853193.jpg") == "01012020_172204"
    assert group_id("01012020_172204image891741.jpg") == "01012020_172204"


def test_group_id_falls_back_to_full_name():
    assert group_id("photo.jpg") == "photo.jpg"


def test_polygon_area_of_unit_square():
    assert polygon_area([0, 1, 1, 0], [0, 0, 1, 1]) == pytest.approx(1.0)


def test_yolo_line_is_normalised():
    line = to_yolo_line(2, [0, 400, 400], [0, 0, 300], width=800, height=600)
    assert line == "2 0.000000 0.000000 0.500000 0.000000 0.500000 0.500000"


def test_yolo_line_clamps_points_outside_the_image():
    line = to_yolo_line(0, [-10, 900, 900], [0, 0, 700], width=800, height=600)
    values = [float(v) for v in line.split()[1:]]
    assert min(values) == 0.0 and max(values) == 1.0


@pytest.mark.parametrize(
    "xs, ys",
    [
        ([0, 10], [0, 10]),  # fewer than 3 points
        ([0, 10, 20], [0, 10]),  # x/y length mismatch
        ([0, 10, 20], [0, 10, 20]),  # collinear: zero area
    ],
)
def test_invalid_polygons_are_rejected(xs, ys):
    assert to_yolo_line(0, xs, ys, width=100, height=100) is None


def test_group_split_keeps_each_group_in_one_split_and_hits_the_fractions():
    groups = {f"g{i}": 1 + i % 3 for i in range(1000)}  # 2,000 images
    assignment = group_split(groups, val_frac=0.1, test_frac=0.1, seed=0)
    assert set(assignment) == set(groups)
    per_split = {s: 0 for s in ("train", "val", "test")}
    for g, split in assignment.items():
        per_split[split] += groups[g]
    total = sum(groups.values())
    assert per_split["test"] / total == pytest.approx(0.1, abs=0.01)
    assert per_split["val"] / total == pytest.approx(0.1, abs=0.01)


def test_group_split_is_reproducible():
    groups = {f"g{i}": 1 for i in range(100)}
    assert group_split(groups, 0.1, 0.1, seed=7) == group_split(
        groups, 0.1, 0.1, seed=7
    )


def test_class_map_has_the_seven_vehide_classes_in_unified_order():
    names, source_to_id = load_class_map(MAPPING)
    assert names == [
        "scratch",
        "dent",
        "tear",
        "puncture",
        "missing_part",
        "glass_broken",
        "lamp_broken",
    ]
    assert names[source_to_id["tray_son"]] == "scratch"
    assert names[source_to_id["rach"]] == "tear"

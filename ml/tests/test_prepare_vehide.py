import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from prepare_vehide import (  # noqa: E402
    capture_time,
    group_split,
    join_groups,
    time_groups,
    load_class_map,
    polygon_area,
    to_yolo_line,
)

MAPPING = Path(__file__).resolve().parents[1] / "configs" / "class_mapping.yaml"


def test_capture_time_reads_plain_prefixed_and_chat_app_names():
    plain = capture_time("03012020_092135image313562.jpg")
    assert plain[0] == "clock"
    # Same photo re-uploaded with a hex prefix: same timestamp.
    assert capture_time("4ef31503012020_092135image313562.jpg") == plain
    assert capture_time("0ab1f427062020_160717image38119.jpg")[0] == "clock"
    assert capture_time("z1689166118967_e4b9c70e3e16c6b2.jpg") == (
        "zalo",
        1689166118.967,
    )
    assert capture_time("2f24d508ba35426b1b24.jpg") is None


def test_time_groups_join_photos_minutes_apart_only():
    names = [
        "13012020_112755image1.jpg",
        "13012020_112801image2.jpg",  # 6 s later: same car
        "13012020_120001image3.jpg",  # 32 min later: another car
        "4ef31513012020_112803image4.jpg",  # prefixed, 8 s after the first
        "photo.jpg",
    ]
    groups = time_groups(names)
    assert groups[names[0]] == groups[names[1]] == groups[names[3]]
    assert groups[names[2]] != groups[names[0]]
    assert groups["photo.jpg"] == "photo.jpg"


def test_join_groups_merges_groups_of_copies():
    groups = {"a": "g1", "b": "g2", "c": "g3", "d": "g3"}
    joined = join_groups(groups, [["a", "c"]])
    assert joined["a"] == joined["c"] == joined["d"]
    assert joined["b"] == "g2"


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

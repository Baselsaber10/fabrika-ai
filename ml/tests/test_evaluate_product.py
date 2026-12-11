import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from evaluate_product import (  # noqa: E402
    Records,
    choose_threshold,
    compatible,
    greedy_match,
    label_path_for,
    list_split,
    overlap_matrices,
    region_counts,
    polygon_to_mask,
    sweep,
)


def box_mask(x0, y0, x1, y1, size=100):
    m = np.zeros((size, size), dtype=bool)
    m[y0:y1, x0:x1] = True
    return m


def test_polygon_to_mask_fills_the_square():
    mask = polygon_to_mask(np.array([[10, 10], [29, 10], [29, 29], [10, 29]]), 50, 50)
    assert mask.sum() == 400
    assert mask[20, 20] and not mask[5, 5]


def test_thin_prediction_inside_wide_label_is_found_only_by_iomin():
    label = box_mask(0, 0, 50, 50)  # wide label region
    thin = box_mask(10, 20, 40, 23)  # thin line inside it
    iou, iomin = overlap_matrices([thin], [label])
    assert iou[0, 0] < 0.1
    assert iomin[0, 0] == pytest.approx(1.0)


def test_compatible_levels():
    assert compatible("class", "dent", "dent")
    assert not compatible("class", "tear", "puncture")
    assert compatible("family", "tear", "puncture")
    assert not compatible("family", "scratch", "dent")
    assert compatible("any", "scratch", "glass_broken")


def test_greedy_match_takes_highest_score_first_and_one_label_each():
    overlap = np.array([[0.8], [0.9]])  # both predictions overlap the single label
    tp, gt_score = greedy_match(
        [0.4, 0.9], ["dent", "dent"], ["dent"], overlap, 0.5, "class"
    )
    assert tp == [False, True]
    assert gt_score == [0.9]


def test_greedy_match_respects_class_level():
    overlap = np.array([[0.9]])
    tp, gt_score = greedy_match([0.9], ["scratch"], ["dent"], overlap, 0.5, "class")
    assert tp == [False] and gt_score == [None]
    tp, gt_score = greedy_match([0.9], ["scratch"], ["dent"], overlap, 0.5, "any")
    assert tp == [True] and gt_score == [0.9]


def test_sweep_counts_precision_and_recall():
    records = Records(
        pred_cls=["dent", "dent", "dent"],
        pred_score=[0.9, 0.6, 0.3],
        pred_tp={"k": [True, False, True]},
        gt_cls=["dent", "dent", "dent", "dent"],
        gt_score={"k": [0.9, 0.3, None, None]},
    )
    rows = {r["conf"]: r for r in sweep(records, ["dent"], "k")}
    assert rows[0.5]["tp"] == 1 and rows[0.5]["fp"] == 1
    assert rows[0.5]["precision"] == pytest.approx(0.5)
    assert rows[0.5]["recall"] == pytest.approx(0.25)
    assert rows[0.25]["recall"] == pytest.approx(0.5)
    assert math.isnan(rows[0.95]["precision"])


def test_choose_threshold_prefers_the_lowest_threshold_reaching_the_target():
    rows = [
        {"conf": 0.2, "tp": 6, "fp": 4, "precision": 0.6, "recall": 0.6},
        {"conf": 0.5, "tp": 4, "fp": 1, "precision": 0.8, "recall": 0.4},
        {"conf": 0.8, "tp": 2, "fp": 0, "precision": 1.0, "recall": 0.2},
    ]
    chosen = choose_threshold(rows, target_precision=0.8)
    assert chosen["conf"] == 0.5 and chosen["reliable"]


def test_choose_threshold_flags_classes_that_never_reach_the_target():
    rows = [
        {"conf": 0.2, "tp": 3, "fp": 7, "precision": 0.3, "recall": 0.6},
        {"conf": 0.6, "tp": 1, "fp": 1, "precision": 0.5, "recall": 0.2},
    ]
    chosen = choose_threshold(rows, target_precision=0.8)
    assert chosen["conf"] == 0.6 and not chosen["reliable"]


def test_list_split_reads_a_folder_or_a_txt_list(tmp_path):
    (tmp_path / "images" / "val").mkdir(parents=True)
    (tmp_path / "images" / "val" / "b.jpg").write_bytes(b"")
    (tmp_path / "images" / "val" / "a.jpg").write_bytes(b"")
    (tmp_path / "val_hitl.txt").write_text("/x/images/val/hitl_1.png\n\n")
    assert [Path(p).name for p in list_split(tmp_path, "images/val")] == [
        "a.jpg",
        "b.jpg",
    ]
    assert list_split(tmp_path, "val_hitl.txt") == ["/x/images/val/hitl_1.png"]


def test_label_path_follows_the_ultralytics_convention():
    assert label_path_for("/d/merged/images/val/x.png") == Path(
        "/d/merged/labels/val/x.txt"
    )


def test_region_counts_merge_fragments_and_respect_thresholds():
    shape = (40, 60)

    def box(y0, y1, x0, x1):
        m = np.zeros(shape, dtype=bool)
        m[y0:y1, x0:x1] = True
        return m

    # Two scratch fragments 3 px apart form one damaged area; a dent sits far away.
    gts = [box(5, 8, 5, 15), box(11, 14, 5, 15), box(30, 35, 45, 55)]
    gt_groups = ["paint", "paint", "panel"]
    # A confident prediction on one fragment, and a weak one on empty paint.
    preds = [box(5, 8, 6, 12), box(30, 35, 5, 10)]
    pred_groups = ["paint", "paint"]
    scores = [0.9, 0.3]
    counts = region_counts(
        gts, gt_groups, preds, pred_groups, scores, ["paint", "panel", "any"], 2, shape
    )
    assert counts[("paint", 0.5)] == [1, 1, 1, 1]  # one area, found, no false alarm
    assert counts[("paint", 0.25)] == [1, 1, 2, 1]  # the weak prediction is false
    assert counts[("panel", 0.5)] == [1, 0, 0, 0]  # the dent is missed
    assert counts[("any", 0.5)] == [2, 1, 1, 1]

    no_merge = region_counts(
        gts, gt_groups, preds, pred_groups, scores, ["paint"], 0, shape
    )
    assert no_merge[("paint", 0.5)] == [2, 1, 1, 1]  # fragments stay separate

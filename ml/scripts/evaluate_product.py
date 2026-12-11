"""Product-level evaluation of a damage segmentation model.

Mask mAP punishes boundary disagreement: if a label outlines a scratch as a wide
region and the model draws a thin line inside it, the damage counts as missed.
For the product, what matters is whether the damage was found, whether its
repair family is right, and how often a reported damage is real.

This script runs the model once on a split at a low confidence, then measures:

  * three match criteria: IoU >= 0.5 (strict), IoU >= 0.3, and IoMin >= 0.5
    (intersection over the smaller mask: a thin prediction inside a wide label
    still counts as found);
  * three levels of agreement: same class, same repair family, any damage;
  * precision and recall per class at every confidence threshold;
  * a recommended confidence threshold per class, the lowest that reaches the
    target precision;
  * image grids of missed damage and false alarms for chosen classes;
  * region-level precision and recall per repair family: labels of one family
    closer than a few pixels are merged into one damaged area, and so are
    predictions. An area counts as found if any prediction of the same family
    touches it. Some datasets outline every small mark of a scuffed panel as
    its own polygon; the product reports damaged areas, not mark counts, so
    this is the measure closest to what the user sees.

Usage on Kaggle:
    python ml/scripts/evaluate_product.py \
        --weights /kaggle/input/.../best.pt \
        --data /kaggle/working/vehide_yolo/data.yaml \
        --out-dir /kaggle/working/product_eval
"""

from __future__ import annotations

import argparse
import csv
import random
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw
from scipy import ndimage

# Classes whose repair advice is the same share a family, so confusing them
# does not change what the user is told to do.
FAMILIES = {
    "scratch": "paint",
    "paint_damage": "paint",
    "dent": "panel",
    "tear": "structural",
    "puncture": "structural",
    "missing_part": "structural",
    "glass_broken": "glass",
    "lamp_broken": "lamp",
    "corrosion": "corrosion",
}

CRITERIA = {"iou50": ("iou", 0.5), "iou30": ("iou", 0.3), "iomin50": ("iomin", 0.5)}
LEVELS = ("class", "family", "any")
THRESHOLDS = [
    round(float(t), 2) for t in np.arange(0.05, 0.96, 0.05)
]  # plain floats for YAML


# ---------------------------------------------------------------- geometry


def polygon_to_mask(points: np.ndarray, height: int, width: int) -> np.ndarray:
    """Rasterise a polygon given in pixel coordinates."""
    canvas = Image.new("1", (width, height), 0)
    if len(points) >= 3:
        ImageDraw.Draw(canvas).polygon([tuple(map(float, p)) for p in points], fill=1)
    return np.array(canvas, dtype=bool)


def overlap_matrices(
    pred_masks: list[np.ndarray], gt_masks: list[np.ndarray]
) -> tuple[np.ndarray, np.ndarray]:
    """IoU and IoMin (intersection over the smaller area) for every pred/gt pair."""
    iou = np.zeros((len(pred_masks), len(gt_masks)))
    iomin = np.zeros_like(iou)
    gt_areas = [m.sum() for m in gt_masks]
    for i, p in enumerate(pred_masks):
        p_area = p.sum()
        if p_area == 0:
            continue
        for j, g in enumerate(gt_masks):
            if gt_areas[j] == 0:
                continue
            inter = np.logical_and(p, g).sum()
            if inter == 0:
                continue
            iou[i, j] = inter / (p_area + gt_areas[j] - inter)
            iomin[i, j] = inter / min(p_area, gt_areas[j])
    return iou, iomin


# ---------------------------------------------------------------- matching


def compatible(level: str, pred_cls: str, gt_cls: str) -> bool:
    if level == "class":
        return pred_cls == gt_cls
    if level == "family":
        return FAMILIES[pred_cls] == FAMILIES[gt_cls]
    return True  # "any": damage was found, whatever its type


def greedy_match(
    scores: list[float],
    pred_classes: list[str],
    gt_classes: list[str],
    overlap: np.ndarray,
    threshold: float,
    level: str,
) -> tuple[list[bool], list[float | None]]:
    """Match predictions to labels in descending score order, one label per prediction.

    Returns, per prediction, whether it matched a label, and per label, the score
    of the prediction that matched it (None if unmatched).
    """
    pred_tp = [False] * len(scores)
    gt_score: list[float | None] = [None] * len(gt_classes)
    for i in sorted(range(len(scores)), key=lambda k: -scores[k]):
        best_j, best_v = -1, threshold
        for j, gt_cls in enumerate(gt_classes):
            if gt_score[j] is not None or not compatible(
                level, pred_classes[i], gt_cls
            ):
                continue
            if overlap[i, j] >= best_v:
                best_j, best_v = j, overlap[i, j]
        if best_j >= 0:
            pred_tp[i] = True
            gt_score[best_j] = scores[i]
    return pred_tp, gt_score


# ---------------------------------------------------------------- metrics


@dataclass
class Records:
    """Per-prediction and per-label outcomes, for every criterion and level."""

    pred_cls: list[str] = field(default_factory=list)
    pred_score: list[float] = field(default_factory=list)
    pred_tp: dict[str, list[bool]] = field(default_factory=dict)
    gt_cls: list[str] = field(default_factory=list)
    gt_score: dict[str, list[float | None]] = field(default_factory=dict)


def sweep(records: Records, classes: list[str], key: str) -> list[dict]:
    """Precision and recall per class at every confidence threshold, for one criterion/level."""
    pred_cls = np.array(records.pred_cls)
    pred_score = np.array(records.pred_score, dtype=float)
    pred_tp = np.array(records.pred_tp[key], dtype=bool)
    gt_cls = np.array(records.gt_cls)
    gt_score = np.array(
        [-1.0 if s is None else s for s in records.gt_score[key]], dtype=float
    )
    rows = []
    for cls in classes:
        p_mask, g_mask = pred_cls == cls, gt_cls == cls
        n_gt = int(g_mask.sum())
        for t in THRESHOLDS:
            above = p_mask & (pred_score >= t)
            tp = int((above & pred_tp).sum())
            fp = int((above & ~pred_tp).sum())
            found = int((g_mask & (gt_score >= t)).sum())
            rows.append(
                {
                    "key": key,
                    "class": cls,
                    "conf": t,
                    "tp": tp,
                    "fp": fp,
                    "precision": tp / (tp + fp) if tp + fp else float("nan"),
                    "recall": found / n_gt if n_gt else float("nan"),
                    "n_labels": n_gt,
                }
            )
    return rows


def choose_threshold(rows: list[dict], target_precision: float) -> dict:
    """Lowest threshold (highest recall) whose precision reaches the target.

    If no threshold reaches it, return the threshold with the best precision and
    flag the class as not reliable on its own.
    """
    usable = [r for r in rows if r["tp"] + r["fp"] > 0]
    if not usable:
        return {"conf": None, "precision": None, "recall": None, "reliable": False}
    reaching = [r for r in usable if r["precision"] >= target_precision]
    if reaching:
        best = min(reaching, key=lambda r: r["conf"])
        reliable = True
    else:
        best = max(usable, key=lambda r: (r["precision"], r["recall"]))
        reliable = False
    return {
        "conf": best["conf"],
        "precision": round(best["precision"], 3),
        "recall": round(best["recall"], 3),
        "reliable": reliable,
    }


# ---------------------------------------------------------------- regions


def region_counts(
    gt_masks: list[np.ndarray],
    gt_groups: list[str],
    pred_masks: list[np.ndarray],
    pred_groups: list[str],
    pred_scores: list[float],
    groups: list[str],
    radius: int,
    shape: tuple[int, int],
) -> dict[tuple[str, float], list[int]]:
    """Region-level outcomes for one image.

    Masks of one group (a repair family, or "any") closer than about 2 * radius
    pixels are merged into one region. Returns, for every group and threshold,
    [label regions, label regions found, predicted regions, predicted regions
    that touch a label region].
    """
    counts: dict[tuple[str, float], list[int]] = {}
    for group in groups:
        gt_union = np.zeros(shape, dtype=bool)
        for m, g in zip(gt_masks, gt_groups):
            if group in ("any", g):
                gt_union |= m
        has_preds = any(group in ("any", g) for g in pred_groups)
        if not gt_union.any() and not has_preds:
            for t in THRESHOLDS:  # nothing of this group in the image
                counts[(group, t)] = [0, 0, 0, 0]
            continue
        if radius:
            gt_union = ndimage.binary_dilation(gt_union, iterations=radius)
        gt_labels, n_gt = ndimage.label(gt_union)

        members = [
            (m, s)
            for m, g, s in zip(pred_masks, pred_groups, pred_scores)
            if group in ("any", g)
        ]
        for t in THRESHOLDS:
            pred_union = np.zeros(shape, dtype=bool)
            for m, s in members:
                if s >= t:
                    pred_union |= m
            if not pred_union.any():
                counts[(group, t)] = [n_gt, 0, 0, 0]
                continue
            if radius:
                pred_union = ndimage.binary_dilation(pred_union, iterations=radius)
            pred_labels, n_pred = ndimage.label(pred_union)
            found = len(set(np.unique(gt_labels[pred_union])) - {0})
            true = len(set(np.unique(pred_labels[gt_union])) - {0})
            counts[(group, t)] = [n_gt, found, n_pred, true]
    return counts


# ---------------------------------------------------------------- data


def read_labels(
    label_path: Path, width: int, height: int, names: list[str]
) -> list[tuple]:
    """YOLO-seg label file -> [(class name, polygon in pixels)]."""
    labels = []
    if not label_path.exists():
        return labels
    for line in label_path.read_text().splitlines():
        values = line.split()
        if len(values) < 7:
            continue
        coords = np.array(values[1:], dtype=float).reshape(-1, 2) * [width, height]
        labels.append((names[int(values[0])], coords))
    return labels


def list_split(root: Path, spec: str) -> list[str]:
    """Images of a split given as a folder or as a .txt list of paths (as in data_<source>.yaml)."""
    target = root / spec
    if target.suffix == ".txt":
        return [
            line.strip() for line in target.read_text().splitlines() if line.strip()
        ]
    return sorted(str(p) for p in target.iterdir())


def label_path_for(image_path: str) -> Path:
    """Ultralytics convention: .../images/<split>/x.jpg -> .../labels/<split>/x.txt"""
    image = Path(image_path)
    return Path(str(image.parent).replace("/images/", "/labels/")) / (
        image.stem + ".txt"
    )


def draw_grid(
    tiles: list[Image.Image], columns: int = 4, tile: int = 256
) -> Image.Image:
    rows = max(1, -(-len(tiles) // columns))
    grid = Image.new("RGB", (columns * tile, rows * tile), "white")
    for k, t in enumerate(tiles):
        grid.paste(
            t.resize((tile, tile)), ((k % columns) * tile, (k // columns) * tile)
        )
    return grid


def crop_tile(
    image_path: str, focus: np.ndarray, gts: list, preds: list
) -> Image.Image:
    """Crop around one polygon; labels in green, predictions in red."""
    img = Image.open(image_path).convert("RGB")
    draw = ImageDraw.Draw(img)
    width = max(2, img.width // 300)
    for _, poly in gts:
        draw.line(
            [tuple(p) for p in poly] + [tuple(poly[0])], fill=(0, 220, 0), width=width
        )
    for _, _, poly in preds:
        draw.line(
            [tuple(p) for p in poly] + [tuple(poly[0])], fill=(255, 40, 40), width=width
        )
    x0, y0 = focus.min(axis=0)
    x1, y1 = focus.max(axis=0)
    side = max(x1 - x0, y1 - y0) * 1.6 + 40
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    box = (cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2)
    return img.crop(tuple(int(v) for v in box))


# ---------------------------------------------------------------- main


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--weights", required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--split", default="val")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument(
        "--eval-size", type=int, default=640, help="long side for mask overlap"
    )
    parser.add_argument("--target-precision", type=float, default=0.8)
    parser.add_argument(
        "--region-px",
        type=int,
        default=6,
        help="dilation in pixels (at --eval-size) that merges nearby marks into one region",
    )
    parser.add_argument(
        "--select-on", default="iou30/family", help="criterion/level for thresholds"
    )
    parser.add_argument("--vis-classes", nargs="*", default=["scratch", "dent"])
    parser.add_argument("--vis-count", type=int, default=16)
    parser.add_argument("--device", default="0")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    from ultralytics import YOLO  # imported here so the tests run without it

    data = yaml.safe_load(args.data.read_text())
    root = Path(data["path"])
    names = [data["names"][k] for k in sorted(data["names"])]
    image_paths = list_split(root, data[args.split])
    print(f"Evaluating {len(image_paths):,} {args.split} images")

    model = YOLO(args.weights)
    keys = [f"{c}/{lv}" for c in CRITERIA for lv in LEVELS]
    records = Records(pred_tp={k: [] for k in keys}, gt_score={k: [] for k in keys})
    per_image = []  # polygons kept for the error grids
    groups = sorted({FAMILIES[n] for n in names}) + ["any"]
    region_totals = {(g, t): [0, 0, 0, 0] for g in groups for t in THRESHOLDS}

    for start in range(0, len(image_paths), 16):
        batch = image_paths[start : start + 16]
        results = model.predict(
            batch,
            imgsz=args.imgsz,
            conf=THRESHOLDS[0],
            device=args.device,
            verbose=False,
        )
        for path, r in zip(batch, results):
            h, w = r.orig_shape
            scale = args.eval_size / max(h, w)
            sh, sw = round(h * scale), round(w * scale)

            gts = read_labels(label_path_for(path), w, h, names)
            preds = []
            if r.masks is not None:
                for poly, c, s in zip(
                    r.masks.xy, r.boxes.cls.tolist(), r.boxes.conf.tolist()
                ):
                    if len(poly) >= 3:
                        preds.append((names[int(c)], float(s), np.asarray(poly)))

            gt_masks = [polygon_to_mask(p * scale, sh, sw) for _, p in gts]
            pred_masks = [polygon_to_mask(p * scale, sh, sw) for _, _, p in preds]
            iou, iomin = overlap_matrices(pred_masks, gt_masks)
            matrices = {"iou": iou, "iomin": iomin}

            scores = [s for _, s, _ in preds]
            p_cls = [c for c, _, _ in preds]
            g_cls = [c for c, _ in gts]
            for crit, (kind, thr) in CRITERIA.items():
                for lv in LEVELS:
                    tp, gs = greedy_match(scores, p_cls, g_cls, matrices[kind], thr, lv)
                    records.pred_tp[f"{crit}/{lv}"].extend(tp)
                    records.gt_score[f"{crit}/{lv}"].extend(gs)
            image_regions = region_counts(
                gt_masks,
                [FAMILIES[c] for c in g_cls],
                pred_masks,
                [FAMILIES[c] for c in p_cls],
                scores,
                groups,
                args.region_px,
                (sh, sw),
            )
            for k, v in image_regions.items():
                region_totals[k] = [a + b for a, b in zip(region_totals[k], v)]
            records.pred_cls.extend(p_cls)
            records.pred_score.extend(scores)
            records.gt_cls.extend(g_cls)
            per_image.append(
                (path, gts, preds, len(records.pred_cls), len(records.gt_cls))
            )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    all_rows = [row for k in keys for row in sweep(records, names, k)]
    with open(args.out_dir / "precision_recall.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)

    # Recommended threshold per class, then recall under every criterion at that threshold.
    chosen = {}
    for cls in names:
        rows = [r for r in all_rows if r["key"] == args.select_on and r["class"] == cls]
        chosen[cls] = choose_threshold(rows, args.target_precision)
    (args.out_dir / "thresholds.yaml").write_text(
        yaml.safe_dump(
            {
                "selected_on": args.select_on,
                "target_precision": args.target_precision,
                "classes": chosen,
            },
            sort_keys=False,
        )
    )

    print(
        f"\nThresholds chosen on {args.select_on}, target precision {args.target_precision}"
    )
    header = f"{'class':<14}{'conf':>6}{'prec':>7}  " + "".join(
        f"{k:>20}" for k in keys
    )
    print("Recall at the chosen threshold per criterion/level:")
    print(header)
    for cls in names:
        t = chosen[cls]["conf"]
        line = f"{cls:<14}{t if t is not None else '-':>6}{chosen[cls]['precision'] or 0:>7.2f}  "
        for k in keys:
            match = [
                r
                for r in all_rows
                if r["key"] == k and r["class"] == cls and r["conf"] == t
            ]
            line += f"{match[0]['recall']:>20.3f}" if match else f"{'-':>20}"
        flag = "" if chosen[cls]["reliable"] else "  (target not reached)"
        print(line + flag)

    # Region level: one threshold per repair family.
    region_rows = []
    for (group, t), (n_gt, found, n_pred, true) in region_totals.items():
        region_rows.append(
            {
                "group": group,
                "conf": t,
                "label_regions": n_gt,
                "found": found,
                "pred_regions": n_pred,
                "true": true,
                "precision": true / n_pred if n_pred else float("nan"),
                "recall": found / n_gt if n_gt else float("nan"),
            }
        )
    with open(args.out_dir / "region_precision_recall.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(region_rows[0]))
        writer.writeheader()
        writer.writerows(region_rows)
    print(
        f"\nRegion level (marks within ~{2 * args.region_px} px merged), "
        f"target precision {args.target_precision}:"
    )
    print(f"{'family':<12}{'regions':>9}{'conf':>7}{'prec':>7}{'recall':>8}")
    region_chosen = {}
    for group in groups:
        rows = [
            {**r, "tp": r["true"], "fp": r["pred_regions"] - r["true"]}
            for r in region_rows
            if r["group"] == group
        ]
        c = choose_threshold(rows, args.target_precision)
        region_chosen[group] = c
        flag = "" if c["reliable"] else "  (target not reached)"
        print(
            f"{group:<12}{rows[0]['label_regions']:>9}"
            f"{c['conf'] if c['conf'] is not None else '-':>7}"
            f"{c['precision'] or 0:>7.2f}{c['recall'] or 0:>8.3f}{flag}"
        )
    (args.out_dir / "region_thresholds.yaml").write_text(
        yaml.safe_dump(
            {
                "region_px": args.region_px,
                "eval_size": args.eval_size,
                "target_precision": args.target_precision,
                "families": region_chosen,
            },
            sort_keys=False,
        )
    )

    # Error grids: missed labels and false alarms at the chosen threshold.
    rng = random.Random(args.seed)
    vis_dir = args.out_dir / "errors"
    vis_dir.mkdir(exist_ok=True)
    key = f"{args.select_on.split('/')[0]}/class"
    for cls in args.vis_classes:
        t = chosen.get(cls, {}).get("conf") or 0.25
        missed, false_alarms = [], []
        prev_p = prev_g = 0
        for path, gts, preds, end_p, end_g in per_image:
            shown = [p for p in preds if p[1] >= t]
            for j, (g_cls, poly) in enumerate(gts):
                s = records.gt_score[key][prev_g + j]
                if g_cls == cls and (s is None or s < t):
                    missed.append((path, poly, gts, shown))
            for i, (p_cls, score, poly) in enumerate(preds):
                if p_cls == cls and score >= t and not records.pred_tp[key][prev_p + i]:
                    false_alarms.append((path, poly, gts, shown))
            prev_p, prev_g = end_p, end_g
        for name, items in (("missed", missed), ("false_alarms", false_alarms)):
            sample = rng.sample(items, min(args.vis_count, len(items)))
            tiles = [crop_tile(p, focus, g, s) for p, focus, g, s in sample]
            if tiles:
                out = vis_dir / f"{cls}_{name}.jpg"
                draw_grid(tiles).save(out, quality=85)
                print(f"Saved {out} ({len(items)} total, {len(tiles)} shown)")


if __name__ == "__main__":
    main()

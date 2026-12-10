"""Prepare the VehiDE dataset for YOLO instance-segmentation training.

Steps:
  1. Read both VehiDE annotation files and merge their 13,945 images.
  2. Drop images whose short side is below --min-side pixels.
  3. Drop corrupt image files (truncated or broken JPEG streams), found by
     fully decoding every image. Skip this with --skip-verify.
  4. Drop images with an EXIF rotation tag (their polygons may not match the
     rotated pixels that OpenCV and Ultralytics load); the count is reported.
  5. Re-split by capture group (the date_time prefix of the file name), so photos
     of the same car never land in two splits. VehiDE's own split puts 18% of
     val images in the same group as a train image.
  6. Convert polygons to YOLO-seg labels with the classes in class_mapping.yaml.
  7. Write images (as symlinks), labels, data.yaml and a split manifest.

Usage on Kaggle:
    python ml/scripts/prepare_vehide.py \
        --data-dir /kaggle/input/.../vehide-dataset-automatic-vehicle-damage-detection \
        --out-dir /kaggle/working/vehide_yolo
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from PIL import Image

ANNOTATION_FILES = {
    "0Train_via_annos.json": "image",
    "0Val_via_annos.json": "validation",
}
GROUP_RE = re.compile(r"^(\d{8}_\d{6})")
EXIF_ORIENTATION_TAG = 274
ROTATED_ORIENTATIONS = {5, 6, 7, 8}  # 90° or 270° turns
MIN_POLYGON_AREA = 1.0  # px², below this a polygon is degenerate


@dataclass
class Record:
    name: str
    path: str
    group: str
    regions: list[dict]
    width: int = 0
    height: int = 0
    orientation: int = 1
    corrupt: bool = False
    split: str = ""
    labels: list[str] = field(default_factory=list)


def group_id(name: str) -> str:
    """Photos with the same date_time prefix were taken in the same second: same car."""
    match = GROUP_RE.match(name)
    return match.group(1) if match else name


def polygon_area(xs: list[float], ys: list[float]) -> float:
    """Shoelace formula."""
    n = len(xs)
    twice_area = sum(
        xs[i] * ys[(i + 1) % n] - xs[(i + 1) % n] * ys[i] for i in range(n)
    )
    return abs(twice_area) / 2


def to_yolo_line(
    class_id: int, xs: list[float], ys: list[float], width: int, height: int
) -> str | None:
    """One YOLO-seg label line: class id, then x y pairs normalised to [0, 1]."""
    if len(xs) != len(ys) or len(xs) < 3:
        return None
    if polygon_area(xs, ys) < MIN_POLYGON_AREA:
        return None
    coords: list[float] = []
    for x, y in zip(xs, ys):
        coords.append(min(max(x / width, 0.0), 1.0))
        coords.append(min(max(y / height, 0.0), 1.0))
    return f"{class_id} " + " ".join(f"{c:.6f}" for c in coords)


def group_split(
    images_per_group: dict[str, int], val_frac: float, test_frac: float, seed: int
) -> dict[str, str]:
    """Assign whole groups to test, then val, then train until each holds its share."""
    groups = sorted(images_per_group)
    random.Random(seed).shuffle(groups)
    total = sum(images_per_group.values())
    filled: Counter[str] = Counter()
    assignment: dict[str, str] = {}
    for g in groups:
        if filled["test"] < test_frac * total:
            split = "test"
        elif filled["val"] < val_frac * total:
            split = "val"
        else:
            split = "train"
        assignment[g] = split
        filled[split] += images_per_group[g]
    return assignment


def load_class_map(mapping_path: Path) -> tuple[list[str], dict[str, int]]:
    """Classes present in VehiDE, in the order of unified_classes."""
    config = yaml.safe_load(mapping_path.read_text())
    vehide_map: dict[str, str | None] = config["sources"]["vehide"]
    used = {c for c in vehide_map.values() if c}
    names = [c for c in config["unified_classes"] if c in used]
    source_to_id = {src: names.index(dst) for src, dst in vehide_map.items() if dst}
    return names, source_to_id


def load_records(data_dir: Path) -> list[Record]:
    records = []
    for ann_file, image_subdir in ANNOTATION_FILES.items():
        index = {
            f: os.path.join(root, f)
            for root, _, files in os.walk(data_dir / image_subdir)
            for f in files
        }
        annotations = json.loads((data_dir / ann_file).read_text())
        for name, item in annotations.items():
            if name not in index:
                raise FileNotFoundError(f"{name} is annotated but has no image file")
            records.append(Record(name, index[name], group_id(name), item["regions"]))
    return records


def read_image_info(record: Record, verify: bool = True) -> None:
    """Read size and EXIF orientation; with verify, decode all pixels to catch corrupt files."""
    try:
        with Image.open(record.path) as im:
            record.width, record.height = im.size
            record.orientation = im.getexif().get(EXIF_ORIENTATION_TAG, 1)
            if verify:
                im.load()  # raises OSError on truncated or broken JPEG data
    except (OSError, SyntaxError):
        record.corrupt = True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument(
        "--mapping",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "configs" / "class_mapping.yaml",
    )
    parser.add_argument("--min-side", type=int, default=320)
    parser.add_argument("--val-frac", type=float, default=0.1)
    parser.add_argument("--test-frac", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=32)
    parser.add_argument(
        "--skip-verify",
        action="store_true",
        help="skip full decoding (faster, misses corrupt files)",
    )
    args = parser.parse_args()

    names, source_to_id = load_class_map(args.mapping)
    records = load_records(args.data_dir)
    print(f"Loaded {len(records):,} annotated images")

    with ThreadPoolExecutor(max_workers=args.workers) as pool:  # I/O bound
        list(
            pool.map(lambda r: read_image_info(r, verify=not args.skip_verify), records)
        )

    dropped: Counter[str] = Counter()
    kept: list[Record] = []
    for r in records:
        if r.corrupt:
            dropped["corrupt image file"] += 1
        elif min(r.width, r.height) < args.min_side:
            dropped["short side < min-side"] += 1
        elif r.orientation in ROTATED_ORIENTATIONS:
            dropped["EXIF rotation tag"] += 1
        else:
            kept.append(r)

    images_per_group = Counter(r.group for r in kept)
    assignment = group_split(images_per_group, args.val_frac, args.test_frac, args.seed)

    instances: Counter[tuple[str, str]] = Counter()
    for r in kept:
        r.split = assignment[r.group]
        for region in r.regions:
            class_id = source_to_id.get(region["class"])
            if class_id is None:
                dropped["regions with unmapped class"] += 1
                continue
            line = to_yolo_line(
                class_id, region["all_x"], region["all_y"], r.width, r.height
            )
            if line is None:
                dropped["degenerate polygons"] += 1
                continue
            r.labels.append(line)
            instances[(names[class_id], r.split)] += 1

    # No car may appear in two splits.
    splits_per_group: dict[str, set[str]] = {}
    for r in kept:
        splits_per_group.setdefault(r.group, set()).add(r.split)
    assert all(
        len(s) == 1 for s in splits_per_group.values()
    ), "a group spans two splits"

    out = args.out_dir
    for split in ("train", "val", "test"):
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)
    for r in kept:
        link = out / "images" / r.split / r.name
        if not link.exists():
            link.symlink_to(r.path)  # Kaggle input is read-only; links save 2.3 GB
        label_path = out / "labels" / r.split / (Path(r.name).stem + ".txt")
        label_path.write_text("\n".join(r.labels) + "\n")

    data_yaml = {
        "path": str(out.resolve()),
        "train": "images/train",
        "val": "images/val",
        "test": "images/test",
        "names": dict(enumerate(names)),
    }
    (out / "data.yaml").write_text(yaml.safe_dump(data_yaml, sort_keys=False))

    with open(out / "split_manifest.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["image", "group", "split", "width", "height", "instances"])
        for r in kept:
            writer.writerow(
                [r.name, r.group, r.split, r.width, r.height, len(r.labels)]
            )

    print("\nDropped:")
    for reason, count in dropped.items():
        print(f"  {reason}: {count:,}")
    split_sizes = Counter(r.split for r in kept)
    print("\nImages per split:", {s: split_sizes[s] for s in ("train", "val", "test")})
    print(f"\n{'class':<14}{'train':>8}{'val':>8}{'test':>8}")
    for name in names:
        row = [instances[(name, s)] for s in ("train", "val", "test")]
        print(f"{name:<14}" + "".join(f"{v:>8,}" for v in row))
    print(f"\nWrote {out / 'data.yaml'}")


if __name__ == "__main__":
    main()

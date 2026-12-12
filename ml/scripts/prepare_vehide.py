"""Prepare the VehiDE dataset for YOLO instance-segmentation training.

Steps:
  1. Read both VehiDE annotation files and merge their 13,945 images.
  2. Drop images whose short side is below --min-side pixels.
  3. Drop corrupt image files (truncated or broken JPEG streams), found by
     fully decoding every image. Skip this with --skip-verify.
  4. Drop images with an EXIF rotation tag (their polygons may not match the
     rotated pixels that OpenCV and Ultralytics load); the count is reported.
  5. Group photos of the same car and re-split by group, so a car never lands in
     two splits. VehiDE's own split puts 18% of val images in the same group as a
     train image. A group is a capture session: photos whose file-name timestamps
     are at most --max-gap-s seconds apart (default 120) (a timestamp may follow a hex prefix, e.g.
     4ef31503012020_092135...). Copies of the same photo under other names are
     found by image_hash.py; their groups are joined and one copy is kept.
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
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from image_hash import duplicate_clusters, fingerprint_image  # noqa: E402

ANNOTATION_FILES = {
    "0Train_via_annos.json": "image",
    "0Val_via_annos.json": "validation",
}
# ddmmyyyy_hhmmss anywhere in the name (lookahead: overlapping candidates)
CLOCK_RE = re.compile(r"(?=(\d{2})(\d{2})(20\d{2})_(\d{2})(\d{2})(\d{2}))")
ZALO_RE = re.compile(r"^z(\d{13})_")  # chat-app exports: milliseconds
MAX_GAP_S = 120  # photos of one car are seconds to a few minutes apart
EPOCH = datetime(1970, 1, 1)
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
    fingerprint: tuple[int, np.ndarray] | None = None
    duplicate: bool = False
    split: str = ""
    labels: list[str] = field(default_factory=list)


def capture_time(name: str) -> tuple[str, float] | None:
    """(naming scheme, seconds) from the file name, or None if it has no timestamp."""
    for m in CLOCK_RE.finditer(name):
        d, mo, y, h, mi, sec = map(int, m.groups())
        try:
            return "clock", (datetime(y, mo, d, h, mi, sec) - EPOCH).total_seconds()
        except ValueError:
            continue  # digits that only look like a date
    m = ZALO_RE.match(name)
    if m:
        return "zalo", int(m.group(1)) / 1000
    return None


def time_groups(names: list[str], max_gap_s: float = MAX_GAP_S) -> dict[str, str]:
    """Group names whose timestamps are at most max_gap_s from the previous photo."""
    timed = sorted((t, n) for n in names if (t := capture_time(n)) is not None)
    groups: dict[str, str] = {}
    previous: tuple[str, float] | None = None
    current = ""
    for (scheme, seconds), name in timed:
        if (
            previous is None
            or scheme != previous[0]
            or seconds - previous[1] > max_gap_s
        ):
            current = f"{scheme}:{name}"
        groups[name] = current
        previous = (scheme, seconds)
    for name in names:
        groups.setdefault(name, name)  # no timestamp: its own group
    return groups


def join_groups(groups: dict[str, str], clusters: list[list[str]]) -> dict[str, str]:
    """Merge the groups of names that are copies of one photo (union-find)."""
    parent: dict[str, str] = {}

    def find(g: str) -> str:
        while parent.get(g, g) != g:
            g = parent[g]
        return g

    for cluster in clusters:
        roots = sorted({find(groups[n]) for n in cluster})
        for r in roots[1:]:
            parent[r] = roots[0]
    return {name: find(g) for name, g in groups.items()}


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
            records.append(Record(name, index[name], "", item["regions"]))
    return records


def read_image_info(record: Record, verify: bool = True) -> None:
    """Read size and EXIF orientation; with verify, decode all pixels to catch corrupt files."""
    try:
        with Image.open(record.path) as im:
            record.width, record.height = im.size
            record.orientation = im.getexif().get(EXIF_ORIENTATION_TAG, 1)
            if verify:
                im.load()  # raises OSError on truncated or broken JPEG data
            record.fingerprint = fingerprint_image(im)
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
    parser.add_argument(
        "--max-gap-s",
        type=float,
        default=MAX_GAP_S,
        help="photos at most this many seconds apart belong to one capture session",
    )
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

    groups = time_groups([r.name for r in kept], args.max_gap_s)
    clusters = [
        sorted(kept[i].name for i in c)
        for c in duplicate_clusters([r.fingerprint for r in kept])
    ]
    groups = join_groups(groups, clusters)
    copies = {name for cluster in clusters for name in cluster[1:]}
    for r in kept:
        r.group = groups[r.name]
        if r.name in copies:
            dropped["duplicate image"] += 1
    kept = [r for r in kept if r.name not in copies]

    images_per_group = Counter(r.group for r in kept)
    largest = images_per_group.most_common(1)[0][1]
    print(
        f"Groups: {len(images_per_group):,}, largest {largest} images, "
        f"copies of one photo found: {len(clusters)}"
    )
    if largest > 0.02 * len(kept):
        print("WARNING: one group holds over 2% of the images; check --max-gap-s")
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

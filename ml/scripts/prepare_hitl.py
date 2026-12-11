"""Prepare the Humans in the Loop car damage dataset for YOLO instance-segmentation.

The dataset (CC0) ships in Supervisely format: one folder with damage labels and
one with car-part labels on the same images. In the public Hugging Face copy the
two folder names are swapped, so the damage folder is found by its classes.

Steps:
  1. Find the folder whose meta.json lists damage classes.
  2. Drop corrupt images and images whose short side is below --min-side.
  3. Map damage classes to the unified classes in class_mapping.yaml.
  4. Split images 80/10/10 at random with a fixed seed.
  5. Write images (as symlinks, prefixed "hitl_"), YOLO-seg labels, data.yaml and
     a split manifest.

Usage on Kaggle:
    python ml/scripts/prepare_hitl.py \
        --data-dir /kaggle/working/hitl \
        --out-dir /kaggle/working/hitl_yolo
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from PIL import Image

from prepare_vehide import to_yolo_line

SOURCE = "hitl"


def find_damage_folder(root: Path) -> Path:
    """Return the Supervisely project folder whose classes include 'Scratch'."""
    for meta in sorted(root.glob("*/meta.json")):
        titles = {c["title"] for c in json.loads(meta.read_text())["classes"]}
        if "Scratch" in titles:
            return meta.parent / "File1"
    raise FileNotFoundError(f"no folder with damage classes under {root}")


def load_source_map(
    mapping_path: Path, source: str
) -> tuple[list[str], dict[str, str | None]]:
    """Unified classes used by one source, in unified order, and its label mapping."""
    config = yaml.safe_load(mapping_path.read_text())
    source_map: dict[str, str | None] = config["sources"][source]
    used = {c for c in source_map.values() if c}
    names = [c for c in config["unified_classes"] if c in used]
    return names, source_map


def safe_name(name: str) -> str:
    """'Car damages 101.png' -> 'hitl_Car_damages_101.png'."""
    return f"{SOURCE}_" + re.sub(r"[^A-Za-z0-9._-]+", "_", name)


def image_split(
    names: list[str], val_frac: float, test_frac: float, seed: int
) -> dict[str, str]:
    order = sorted(names)
    random.Random(seed).shuffle(order)
    n_test, n_val = round(len(order) * test_frac), round(len(order) * val_frac)
    return {
        name: "test" if i < n_test else "val" if i < n_test + n_val else "train"
        for i, name in enumerate(order)
    }


def check_image(path: Path) -> tuple[int, int] | None:
    """Image size, or None if the file cannot be fully decoded."""
    try:
        with Image.open(path) as im:
            size = im.size
            im.load()
        return size
    except (OSError, SyntaxError):
        return None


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
    args = parser.parse_args()

    names, source_map = load_source_map(args.mapping, SOURCE)
    folder = find_damage_folder(args.data_dir)
    ann_files = sorted((folder / "ann").glob("*.json"))
    print(f"Damage labels in {folder}: {len(ann_files):,} images")

    image_paths = [folder / "img" / f.name[: -len(".json")] for f in ann_files]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        sizes = list(pool.map(check_image, image_paths))

    dropped: Counter[str] = Counter()
    kept = []
    for ann_file, img_path, size in zip(ann_files, image_paths, sizes):
        if size is None:
            dropped["corrupt or missing image"] += 1
        elif min(size) < args.min_side:
            dropped["short side < min-side"] += 1
        else:
            kept.append((ann_file, img_path, size))

    split_of = image_split(
        [p.name for _, p, _ in kept], args.val_frac, args.test_frac, args.seed
    )
    out = args.out_dir
    for split in ("train", "val", "test"):
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)

    instances: Counter[tuple[str, str]] = Counter()
    manifest = []
    for ann_file, img_path, (width, height) in kept:
        split = split_of[img_path.name]
        lines = []
        for obj in json.loads(ann_file.read_text())["objects"]:
            if obj.get("geometryType") != "polygon":
                dropped["non-polygon objects"] += 1
                continue
            target = source_map.get(obj["classTitle"])
            if target is None:
                dropped[f"unmapped class: {obj['classTitle']}"] += 1
                continue
            points = obj["points"]["exterior"]
            xs, ys = [p[0] for p in points], [p[1] for p in points]
            line = to_yolo_line(names.index(target), xs, ys, width, height)
            if line is None:
                dropped["degenerate polygons"] += 1
                continue
            lines.append(line)
            instances[(target, split)] += 1

        name = safe_name(img_path.name)
        link = out / "images" / split / name
        if not link.exists():
            link.symlink_to(img_path.resolve())
        (out / "labels" / split / (Path(name).stem + ".txt")).write_text(
            "\n".join(lines) + ("\n" if lines else "")
        )
        manifest.append([name, SOURCE, split, width, height, len(lines)])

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
        writer.writerow(["image", "source", "split", "width", "height", "instances"])
        writer.writerows(manifest)

    print("\nDropped:")
    for reason, count in dropped.items():
        print(f"  {reason}: {count:,}")
    split_sizes = Counter(row[2] for row in manifest)
    print("\nImages per split:", {s: split_sizes[s] for s in ("train", "val", "test")})
    print(f"\n{'class':<14}{'train':>8}{'val':>8}{'test':>8}")
    for name in names:
        row = [instances[(name, s)] for s in ("train", "val", "test")]
        print(f"{name:<14}" + "".join(f"{v:>8,}" for v in row))
    print(f"\nWrote {out / 'data.yaml'}")


if __name__ == "__main__":
    main()

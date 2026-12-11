"""Merge prepared YOLO-seg datasets into one training set.

Each input keeps its own train/val/test split. Class ids are remapped by name
to the order of unified_classes in class_mapping.yaml.

Duplicates across inputs are found with a difference hash (dHash) of each image.
If the same image sits in two splits, the copy in the evaluation split (test,
then val) is kept and the training copy is dropped, so no image is both trained
on and evaluated.

Besides the merged data.yaml, the script writes data_<source>.yaml for every
input, whose val and test lists hold only that source's images, so each source
can be evaluated on its own.

Usage on Kaggle:
    python ml/scripts/merge_yolo.py \
        --datasets vehide=/kaggle/working/vehide_yolo/data.yaml \
                   hitl=/kaggle/working/hitl_yolo/data.yaml \
        --out-dir /kaggle/working/merged_yolo
"""

from __future__ import annotations

import argparse
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from PIL import Image

SPLITS = ("train", "val", "test")
SPLIT_PRIORITY = {"test": 0, "val": 1, "train": 2}  # lower is kept on a duplicate


def dhash(path: str | Path, size: int = 8) -> int:
    """Difference hash: robust to resizing and recompression, cheap to compute."""
    with Image.open(path) as im:
        gray = im.convert("L").resize((size + 1, size), Image.BILINEAR)
    px = gray.tobytes()  # one byte per pixel in mode "L"
    bits = 0
    for row in range(size):
        for col in range(size):
            left, right = px[row * (size + 1) + col], px[row * (size + 1) + col + 1]
            bits = (bits << 1) | int(left > right)
    return bits


def remap_label(text: str, old_names: dict[int, str], new_index: dict[str, int]) -> str:
    """Rewrite the class id at the start of every YOLO label line."""
    lines = []
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        parts[0] = str(new_index[old_names[int(parts[0])]])
        lines.append(" ".join(parts))
    return "\n".join(lines) + ("\n" if lines else "")


def choose_duplicates(items: list[dict]) -> list[dict]:
    """Of images sharing a hash, keep the one in the highest-priority split."""
    by_hash: dict[int, list[dict]] = {}
    for item in items:
        by_hash.setdefault(item["hash"], []).append(item)
    dropped = []
    for group in by_hash.values():
        if len(group) > 1:
            group.sort(key=lambda it: (SPLIT_PRIORITY[it["split"]], it["source"]))
            dropped.extend(group[1:])
    return dropped


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--datasets", nargs="+", required=True, help="source=path/to/data.yaml"
    )
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument(
        "--mapping",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "configs" / "class_mapping.yaml",
    )
    parser.add_argument("--workers", type=int, default=32)
    args = parser.parse_args()

    unified = yaml.safe_load(args.mapping.read_text())["unified_classes"]
    inputs = []
    for spec in args.datasets:
        source, path = spec.split("=", 1)
        data = yaml.safe_load(Path(path).read_text())
        names = {int(k): v for k, v in data["names"].items()}
        unknown = set(names.values()) - set(unified)
        if unknown:
            raise ValueError(
                f"{source}: classes not in unified_classes: {sorted(unknown)}"
            )
        inputs.append((source, Path(data["path"]), names))

    present = {n for _, _, names in inputs for n in names.values()}
    merged_names = [n for n in unified if n in present]
    new_index = {n: i for i, n in enumerate(merged_names)}

    items = []
    for source, root, names in inputs:
        for split in SPLITS:
            image_dir = root / "images" / split
            if not image_dir.exists():
                continue
            for image in sorted(image_dir.iterdir()):
                items.append(
                    {
                        "source": source,
                        "split": split,
                        "image": image,
                        "label": root / "labels" / split / (image.stem + ".txt"),
                        "names": names,
                    }
                )
    print(f"Read {len(items):,} images from {len(inputs)} datasets")

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        hashes = list(pool.map(lambda it: dhash(it["image"]), items))
    for item, h in zip(items, hashes):
        item["hash"] = h
    dropped = choose_duplicates(items)
    dropped_ids = {id(it) for it in dropped}
    kept = [it for it in items if id(it) not in dropped_ids]

    out = args.out_dir
    for split in SPLITS:
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)

    taken: set[str] = set()
    per_source_lists: dict[tuple[str, str], list[str]] = {}
    instances: Counter[tuple[str, str]] = Counter()
    for item in kept:
        name = item["image"].name
        if name in taken:  # same file name from two sources
            name = f"{item['source']}_{name}"
        taken.add(name)
        link = out / "images" / item["split"] / name
        if not link.exists():
            link.symlink_to(os.path.realpath(item["image"]))
        text = item["label"].read_text() if item["label"].exists() else ""
        label = remap_label(text, item["names"], new_index)
        (out / "labels" / item["split"] / (Path(name).stem + ".txt")).write_text(label)
        per_source_lists.setdefault((item["source"], item["split"]), []).append(
            str(link)
        )
        for line in label.splitlines():
            instances[(merged_names[int(line.split()[0])], item["split"])] += 1

    names_dict = dict(enumerate(merged_names))
    merged_yaml = {
        "path": str(out.resolve()),
        "train": "images/train",
        "val": "images/val",
        "test": "images/test",
        "names": names_dict,
    }
    (out / "data.yaml").write_text(yaml.safe_dump(merged_yaml, sort_keys=False))
    for source, _, _ in inputs:
        for split in ("val", "test"):
            paths = per_source_lists.get((source, split), [])
            (out / f"{split}_{source}.txt").write_text("\n".join(paths) + "\n")
        source_yaml = {
            "path": str(out.resolve()),
            "train": "images/train",
            "val": f"val_{source}.txt",
            "test": f"test_{source}.txt",
            "names": names_dict,
        }
        (out / f"data_{source}.yaml").write_text(
            yaml.safe_dump(source_yaml, sort_keys=False)
        )

    kept_by_hash = {it["hash"]: it for it in kept}
    rows = ["dropped,kept,dropped_path,kept_path"]
    print(f"\nDuplicates dropped: {len(dropped):,} (dropped -> kept)")
    for item in dropped:
        partner = kept_by_hash[item["hash"]]
        pair = [
            f"{it['source']}/{it['split']}/{it['image'].name}" for it in (item, partner)
        ]
        rows.append(",".join(pair + [str(item["image"]), str(partner["image"])]))
        print(f"  {pair[0]} -> {pair[1]}")
    (out / "duplicates.csv").write_text("\n".join(rows) + "\n")
    counts = Counter((it["source"], it["split"]) for it in kept)
    print("\nImages per source and split:")
    for source, _, _ in inputs:
        print(
            f"  {source:<10}"
            + "".join(f"{s}={counts[(source, s)]:>7,}  " for s in SPLITS)
        )
    print(f"\n{'class':<14}{'train':>8}{'val':>8}{'test':>8}")
    for name in merged_names:
        row = [instances[(name, s)] for s in SPLITS]
        print(f"{name:<14}" + "".join(f"{v:>8,}" for v in row))
    print(
        f"\nWrote {out / 'data.yaml'} and data_<source>.yaml for per-source evaluation"
    )


if __name__ == "__main__":
    main()

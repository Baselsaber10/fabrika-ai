"""Count val and test images that share a capture session with training images.

Reads a split_manifest.csv written by prepare_vehide.py (any version) and groups
its images into capture sessions with the current rule (photos at most
--max-gap-s seconds apart). An evaluation image whose session also holds
training images is a near-duplicate leak: another photo of the same car,
seconds away, was trained on.

Usage:
    python ml/scripts/check_split_leakage.py --manifest old/split_manifest.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_vehide import MAX_GAP_S, time_groups  # noqa: E402


def leaked(rows: list[dict], max_gap_s: float) -> dict[str, tuple[int, int]]:
    """Per evaluation split: (images sharing a session with train, all images)."""
    sessions = time_groups([r["image"] for r in rows], max_gap_s)
    splits_in_session: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        splits_in_session[sessions[r["image"]]].add(r["split"])
    result = {}
    for split in ("val", "test"):
        members = [r for r in rows if r["split"] == split]
        hits = sum("train" in splits_in_session[sessions[r["image"]]] for r in members)
        result[split] = (hits, len(members))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--max-gap-s", type=float, default=MAX_GAP_S)
    args = parser.parse_args()
    with open(args.manifest) as f:
        rows = list(csv.DictReader(f))
    for split, (hits, total) in leaked(rows, args.max_gap_s).items():
        print(
            f"{split}: {hits:,} of {total:,} images ({hits / total:.1%}) share a "
            f"capture session with training images"
        )


if __name__ == "__main__":
    main()

"""Find copies of the same photo.

A difference hash (dHash) proposes candidates cheaply; a 32 x 32 grayscale
thumbnail comparison confirms them. The hash alone is not enough: two different
low-texture photos (a smooth panel with one dark line) can share a 64-bit dHash,
as two pairs in VehiDE did.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

HASH_SIZE = 8
THUMB_SIZE = 32
MAX_MEAN_DIFF = 12.0  # gray levels; resized or re-encoded copies differ by a few


def fingerprint(path: str | Path) -> tuple[int, np.ndarray]:
    """dHash of the image file and a small grayscale thumbnail of it."""
    with Image.open(path) as im:
        return fingerprint_image(im)


def fingerprint_image(im: Image.Image) -> tuple[int, np.ndarray]:
    gray = im.convert("L")
    small = gray.resize((HASH_SIZE + 1, HASH_SIZE), Image.BILINEAR).tobytes()
    thumb = np.asarray(
        gray.resize((THUMB_SIZE, THUMB_SIZE), Image.BILINEAR), dtype=np.int16
    )
    bits = 0
    for row in range(HASH_SIZE):
        for col in range(HASH_SIZE):
            left = small[row * (HASH_SIZE + 1) + col]
            right = small[row * (HASH_SIZE + 1) + col + 1]
            bits = (bits << 1) | int(left > right)
    return bits, thumb


def same_image(
    a: np.ndarray, b: np.ndarray, max_mean_diff: float = MAX_MEAN_DIFF
) -> bool:
    return float(np.abs(a - b).mean()) <= max_mean_diff


def duplicate_clusters(prints: list[tuple[int, np.ndarray]]) -> list[list[int]]:
    """Indices of confirmed copies, as clusters of two or more."""
    by_hash: dict[int, list[int]] = {}
    for i, (h, _) in enumerate(prints):
        by_hash.setdefault(h, []).append(i)
    clusters = []
    for members in by_hash.values():
        remaining = list(members)
        while len(remaining) > 1:
            seed = remaining.pop(0)
            copies = [j for j in remaining if same_image(prints[seed][1], prints[j][1])]
            if copies:
                clusters.append([seed, *copies])
                remaining = [j for j in remaining if j not in copies]
    return clusters

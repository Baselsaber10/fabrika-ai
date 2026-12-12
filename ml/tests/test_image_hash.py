import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from image_hash import duplicate_clusters, fingerprint  # noqa: E402


def smooth_image(seed: int) -> Image.Image:
    rng = np.random.default_rng(seed)
    small = rng.integers(0, 255, (24, 32, 3), dtype=np.uint8)
    return Image.fromarray(small).resize((320, 240), Image.BILINEAR)


def test_resized_and_reencoded_copy_is_a_duplicate(tmp_path):
    img = smooth_image(1)
    img.save(tmp_path / "a.png")
    img.resize((160, 120)).save(tmp_path / "a_small.jpg", quality=85)
    smooth_image(2).save(tmp_path / "b.png")
    prints = [fingerprint(tmp_path / n) for n in ("a.png", "a_small.jpg", "b.png")]
    assert prints[0][0] == prints[1][0]
    assert duplicate_clusters(prints) == [[0, 1]]


def test_same_hash_different_photo_is_not_a_duplicate(tmp_path):
    # Two smooth left-to-right ramps: identical dHash, clearly different pixels.
    ramp = np.tile(np.arange(320, dtype=np.float32), (240, 1)) / 320
    Image.fromarray((ramp * 100).astype(np.uint8)).save(tmp_path / "dark.png")
    Image.fromarray((ramp * 100 + 150).astype(np.uint8)).save(tmp_path / "light.png")
    prints = [fingerprint(tmp_path / n) for n in ("dark.png", "light.png")]
    assert prints[0][0] == prints[1][0]
    assert duplicate_clusters(prints) == []

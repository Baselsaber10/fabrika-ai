import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import create_app
from app.settings import Settings
from core.segmenter import Detection


def photo_bytes(size=(800, 600), fmt="JPEG", exif_orientation=None) -> bytes:
    rng = np.random.default_rng(0)
    img = Image.fromarray(rng.integers(0, 255, (size[1], size[0], 3), dtype=np.uint8))
    buf = io.BytesIO()
    kwargs = {}
    if exif_orientation:
        exif = img.getexif()
        exif[274] = exif_orientation
        kwargs["exif"] = exif
    img.save(buf, fmt, **kwargs)
    return buf.getvalue()


def fake_segment(rgb: np.ndarray) -> list[Detection]:
    """A dent covering 5% of the photo at 0.9 and a weak scratch at 0.3."""
    h, w = rgb.shape[:2]
    dent = np.zeros((h, w), bool)
    dent[: int(h * 0.25), : int(w * 0.2)] = True
    scratch = np.zeros((h, w), bool)
    scratch[h // 2 : h // 2 + 6, : w // 2] = True
    return [
        Detection(2, "dent", 0.9, (0, 0, w * 0.2, h * 0.25), dent),
        Detection(0, "scratch", 0.3, (0, h / 2, w / 2, h / 2 + 6), scratch),
        Detection(0, "scratch", 0.1, (0, 0, 10, 10), scratch),  # below suggest_conf
    ]


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(Settings(), segment=fake_segment))

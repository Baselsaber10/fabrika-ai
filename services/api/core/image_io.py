"""Decode uploaded photos safely and drop their metadata."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_PIXELS = 40_000_000  # a 12 MP phone photo is about 12 million pixels
MIN_SIDE = 320


class InvalidImage(ValueError):
    """The upload is not a photo the service accepts; the message is safe to show."""


def decode_image(data: bytes) -> np.ndarray:
    """Return the photo as an RGB uint8 array, upright, with no metadata kept.

    The EXIF orientation tag is applied to the pixels and then discarded with the
    rest of the metadata (GPS position, device, time), which never leaves this
    function.
    """
    try:
        with Image.open(io.BytesIO(data)) as im:
            if im.format not in ALLOWED_FORMATS:
                raise InvalidImage("Send a JPEG, PNG or WebP photo.")
            if im.width * im.height > MAX_PIXELS:
                raise InvalidImage("The photo is too large.")
            im = ImageOps.exif_transpose(im)
            rgb = np.asarray(im.convert("RGB"))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise InvalidImage("The file is not a readable photo.") from exc
    if min(rgb.shape[:2]) < MIN_SIDE:
        raise InvalidImage(
            f"The photo is too small; the short side must be at least {MIN_SIDE} px."
        )
    return rgb

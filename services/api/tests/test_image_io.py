import pytest

from core.image_io import InvalidImage, decode_image
from tests.conftest import photo_bytes


def test_decodes_jpeg_and_png():
    assert decode_image(photo_bytes()).shape == (600, 800, 3)
    assert decode_image(photo_bytes(fmt="PNG")).shape == (600, 800, 3)


def test_applies_exif_rotation_before_dropping_metadata():
    rotated = decode_image(photo_bytes(exif_orientation=6))  # 90 degrees
    assert rotated.shape == (800, 600, 3)


@pytest.mark.parametrize(
    "data",
    [b"not an image", photo_bytes(size=(200, 150)), photo_bytes(fmt="GIF")],
)
def test_rejects_non_photos_and_small_or_unsupported_images(data):
    with pytest.raises(InvalidImage):
        decode_image(data)

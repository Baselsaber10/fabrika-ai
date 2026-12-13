"""Bilinear resizing in NumPy that matches OpenCV's INTER_LINEAR.

OpenCV alone is over 100 MB installed, too large for a serverless function;
the API only needs this one operation from it. Pixel centres are aligned the
OpenCV way (half-pixel offset, edge clamping), so results match cv2.resize to
within one gray level on uint8 images.
"""

from __future__ import annotations

import numpy as np


def _axis(out_n: int, in_n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    src = (np.arange(out_n) + 0.5) * (in_n / out_n) - 0.5
    i0 = np.floor(src).astype(np.int64)
    frac = (src - i0).astype(np.float32)
    frac[i0 < 0] = 0.0
    i0 = np.clip(i0, 0, in_n - 1)
    frac[i0 >= in_n - 1] = 0.0
    i1 = np.minimum(i0 + 1, in_n - 1)
    return i0, i1, frac


def resize_bilinear(img: np.ndarray, width: int, height: int) -> np.ndarray:
    """Resize an H x W or H x W x C array to height x width."""
    y0, y1, fy = _axis(height, img.shape[0])
    x0, x1, fx = _axis(width, img.shape[1])
    src = img.astype(np.float32)
    top = src[y0][:, x0], src[y0][:, x1]
    bottom = src[y1][:, x0], src[y1][:, x1]
    if img.ndim == 3:
        fx = fx[None, :, None]
        fy = fy[:, None, None]
    else:
        fx = fx[None, :]
        fy = fy[:, None]
    row_top = top[0] * (1 - fx) + top[1] * fx
    row_bottom = bottom[0] * (1 - fx) + bottom[1] * fx
    out = row_top * (1 - fy) + row_bottom * fy
    if img.dtype == np.uint8:
        return np.clip(np.rint(out), 0, 255).astype(np.uint8)
    return out.astype(img.dtype)

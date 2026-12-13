import numpy as np

from core.segmenter import Segmenter, letterbox, nms


def test_letterbox_keeps_aspect_ratio_and_centers():
    lb = letterbox(np.zeros((600, 800, 3), np.uint8), 640)
    assert lb.image.shape == (640, 640, 3)
    assert lb.ratio == 0.8 and lb.pad_x == 0 and lb.pad_y == 80


def test_nms_drops_overlapping_lower_scores():
    boxes = np.array([[0, 0, 10, 10], [1, 1, 11, 11], [20, 20, 30, 30]], float)
    assert nms(boxes, np.array([0.9, 0.8, 0.7]), 0.5) == [0, 2]


def test_postprocess_maps_boxes_to_the_photo_and_masks_to_the_model_view():
    seg = Segmenter.__new__(Segmenter)  # no ONNX session needed
    seg.names = {0: "dent", 1: "scratch"}
    seg.size = 640
    # One anchor: a box at the centre of the letterboxed image, class 0 at 0.9,
    # and mask coefficients that switch on one prototype filled with +5.
    preds = np.zeros((2 + 4 + 32, 1), np.float32)
    preds[:4, 0] = [320, 320, 200, 100]  # cx, cy, w, h
    preds[4, 0] = 0.9
    preds[6, 0] = 1.0
    protos = np.zeros((32, 160, 160), np.float32)
    protos[0] = 5.0
    photo = np.zeros((600, 800, 3), np.uint8)
    lb = letterbox(photo, 640)
    (det,) = seg._postprocess(preds, protos, lb, (600, 800), 0.25, 0.7, 100)
    assert det.class_name == "dent" and det.confidence == np.float32(0.9)
    x1, y1, x2, y2 = det.box
    assert (round(x1), round(y1), round(x2), round(y2)) == (275, 238, 525, 362)
    # The mask covers the photo at model scale: 640 x 480 for an 800 x 600 photo.
    assert det.mask.shape == (480, 640)
    ys, xs = np.nonzero(det.mask)
    assert (xs.min(), xs.max(), ys.min(), ys.max()) == (220, 419, 190, 289)


def test_onnxruntime_telemetry_is_off():
    import os

    import core.segmenter  # noqa: F401

    assert os.environ["ORT_DISABLE_TELEMETRY"] == "1"

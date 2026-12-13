"""Run the YOLO26 instance-segmentation model exported to ONNX.

Pre- and post-processing follow Ultralytics' predictor for a model exported
without NMS: letterbox to the model size, class-aware NMS, mask prototypes
combined with per-detection coefficients and cropped to the box. Masks are
returned at the resolution the model saw the photo (at most 640 px on the long
side): enough for outlines and areas, which are reported as fractions.
"""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass
from pathlib import Path

# onnxruntime 1.32 starts usage telemetry when it is imported. Nothing about
# our users should leave the server, so switch it off before the import.
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")

import numpy as np  # noqa: E402
import onnxruntime as ort  # noqa: E402

from core.resize import resize_bilinear

PAD_VALUE = 114
MAX_WH = 7680  # box offset per class, so NMS never compares two classes


@dataclass
class Detection:
    class_id: int
    class_name: str
    confidence: float
    box: tuple[float, float, float, float]  # x1, y1, x2, y2 in photo pixels
    mask: np.ndarray  # bool, the photo scaled to the model input (same aspect ratio)


@dataclass
class Letterbox:
    image: np.ndarray  # model input, height x width x 3, uint8
    ratio: float
    pad_x: int
    pad_y: int


def letterbox(rgb: np.ndarray, size: int) -> Letterbox:
    h, w = rgb.shape[:2]
    r = min(size / h, size / w)
    new_w, new_h = round(w * r), round(h * r)
    dw, dh = (size - new_w) / 2, (size - new_h) / 2
    resized = resize_bilinear(rgb, new_w, new_h)
    top, bottom = round(dh - 0.1), round(dh + 0.1)
    left, right = round(dw - 0.1), round(dw + 0.1)
    padded = np.pad(
        resized, ((top, bottom), (left, right), (0, 0)), constant_values=PAD_VALUE
    )
    return Letterbox(padded, r, left, top)


def box_iou(box: np.ndarray, boxes: np.ndarray) -> np.ndarray:
    x1 = np.maximum(box[0], boxes[:, 0])
    y1 = np.maximum(box[1], boxes[:, 1])
    x2 = np.minimum(box[2], boxes[:, 2])
    y2 = np.minimum(box[3], boxes[:, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area = lambda b: (b[..., 2] - b[..., 0]) * (b[..., 3] - b[..., 1])  # noqa: E731
    return inter / (area(box) + area(boxes) - inter + 1e-9)


def nms(boxes: np.ndarray, scores: np.ndarray, iou_threshold: float) -> list[int]:
    order = np.argsort(-scores, kind="stable")
    keep = []
    while order.size:
        i = order[0]
        keep.append(int(i))
        if order.size == 1:
            break
        ious = box_iou(boxes[i], boxes[order[1:]])
        order = order[1:][ious <= iou_threshold]
    return keep


class Segmenter:
    def __init__(self, model_path: str | Path, threads: int = 2):
        ort.disable_telemetry_events()  # in case it was imported elsewhere first
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        self.session = ort.InferenceSession(
            str(model_path), options, providers=["CPUExecutionProvider"]
        )
        meta = self.session.get_modelmeta().custom_metadata_map
        if meta.get("end2end") == "True":
            raise ValueError("Export the model without NMS (end2end=False).")
        self.names: dict[int, str] = ast.literal_eval(meta["names"])
        self.size = int(self.session.get_inputs()[0].shape[2])
        self.input_name = self.session.get_inputs()[0].name
        self.version = meta.get("date", "unknown")

    def __call__(
        self,
        rgb: np.ndarray,
        conf: float = 0.05,
        iou: float = 0.7,
        max_det: int = 100,
    ) -> list[Detection]:
        lb = letterbox(rgb, self.size)
        blob = lb.image.transpose(2, 0, 1)[None].astype(np.float32) / 255.0
        preds, protos = self.session.run(None, {self.input_name: blob})
        return self._postprocess(
            preds[0], protos[0], lb, rgb.shape[:2], conf, iou, max_det
        )

    def _postprocess(
        self,
        preds: np.ndarray,
        protos: np.ndarray,
        lb: Letterbox,
        photo_hw: tuple[int, int],
        conf: float,
        iou: float,
        max_det: int,
    ) -> list[Detection]:
        nc = len(self.names)
        preds = preds.T  # anchors x (4 + nc + 32)
        class_scores = preds[:, 4 : 4 + nc]
        class_ids = class_scores.argmax(1)
        scores = class_scores[np.arange(len(preds)), class_ids]
        keep = scores > conf
        preds, class_ids, scores = preds[keep], class_ids[keep], scores[keep]
        if not len(preds):
            return []
        xywh = preds[:, :4]
        boxes = np.concatenate(
            [xywh[:, :2] - xywh[:, 2:] / 2, xywh[:, :2] + xywh[:, 2:] / 2], 1
        )
        kept = nms(boxes + class_ids[:, None] * MAX_WH, scores, iou)[:max_det]
        boxes, class_ids, scores = boxes[kept], class_ids[kept], scores[kept]
        coeffs = preds[kept, 4 + nc :]

        c, mh, mw = protos.shape
        logits = (coeffs @ protos.reshape(c, -1)).reshape(-1, mh, mw)
        h, w = photo_hw
        size = self.size
        unpad_w, unpad_h = round(w * lb.ratio), round(h * lb.ratio)
        detections = []
        for logit, box, cls, score in zip(logits, boxes, class_ids, scores):
            up = resize_bilinear(logit, size, size)
            x1, y1, x2, y2 = box
            crop = np.zeros_like(up, dtype=bool)
            crop[
                max(int(y1), 0) : max(int(np.ceil(y2)), 0),
                max(int(x1), 0) : max(int(np.ceil(x2)), 0),
            ] = True
            up = np.where(crop, up, -1.0)
            mask = up[lb.pad_y : lb.pad_y + unpad_h, lb.pad_x : lb.pad_x + unpad_w] > 0
            photo_box = (
                float(np.clip((x1 - lb.pad_x) / lb.ratio, 0, w)),
                float(np.clip((y1 - lb.pad_y) / lb.ratio, 0, h)),
                float(np.clip((x2 - lb.pad_x) / lb.ratio, 0, w)),
                float(np.clip((y2 - lb.pad_y) / lb.ratio, 0, h)),
            )
            detections.append(
                Detection(int(cls), self.names[int(cls)], float(score), photo_box, mask)
            )
        return detections

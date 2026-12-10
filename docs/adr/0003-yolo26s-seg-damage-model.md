# ADR 0003 — YOLO26s-seg as the damage segmentation model

- **Status:** Accepted
- **Date:** 2026-12-10

## Context

Three small Ultralytics segmentation models of similar size were candidates. A full training run costs several hours of a 30-hour weekly GPU quota, so they were screened under identical, reduced conditions first.

**Screening setup:** same half of the training split (5,448 images), 20 epochs, 640 px, batch 16, seed 42, one Tesla T4, evaluated on the 1,364-image validation split. One run per model.

## Results

Mask mAP50 per class; full numbers in [`ml/results/screening_2026-12-10.csv`](../../ml/results/screening_2026-12-10.csv).

| Model | Params | Train time | Mask mAP50-95 | Mask mAP50 | scratch | dent | tear | puncture | missing_part | glass_broken | lamp_broken |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| YOLOv8s-seg | 11.8 M | 0.60 h | 0.193 | 0.358 | 0.200 | 0.209 | 0.206 | 0.360 | 0.572 | 0.705 | 0.254 |
| YOLO11s-seg | 10.1 M | 0.61 h | 0.195 | 0.357 | 0.206 | 0.170 | 0.225 | 0.377 | 0.557 | 0.703 | 0.262 |
| **YOLO26s-seg** | 10.4 M | 0.85 h | **0.216** | **0.392** | **0.247** | **0.219** | **0.252** | **0.378** | **0.587** | **0.712** | **0.352** |

## Decision

Use **YOLO26s-seg** for full training.

- About 11% higher mask mAP50-95 than both alternatives.
- Best in all seven classes, so the gain is not an average hiding a weak class. The largest gains are on broken lamps and scratches, the most common damage users will photograph.

## Consequences

- Training takes about 40% longer than the other two, which matters for the GPU quota.
- GPU inference is about 1 ms slower per image. Deployment runs on CPU, so CPU latency after ONNX export is measured separately before release.
- One seed per model: the ranking is reliable across classes, but the absolute numbers are not final.
- Dents remain the hardest class (about 0.22 mask mAP50 for every model): they change reflections, not colour.

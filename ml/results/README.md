# Results

All numbers are on the group-aware **validation** split (1,364 images) unless the file name says `test`.
The test split stays untouched until the final model is chosen.

| File | Run |
| --- | --- |
| `screening_2026-12-10.csv` | YOLOv8s / YOLO11s / YOLO26s-seg, half the train split, 20 epochs, 640 px ([ADR 0003](../../docs/adr/0003-yolo26s-seg-damage-model.md)) |
| `full_yolo26s_640_val.csv` | YOLO26s-seg, full train split (10,897 images), 80 epochs, 640 px, batch 16, seed 42, MuSGD (auto), 6.1 h on one Tesla T4. Mask mAP50-95 0.285, mask mAP50 0.486 |

| `resolution_probe_val.csv` | The 640 px YOLO26s-seg model evaluated at 640, 800 and 1024 px, without retraining. Every class drops at larger sizes; scratches stay flat at 800 px (0.277 vs 0.279 AP50) |

Precision and recall are at the confidence that maximises F1, as reported by Ultralytics.

## Published reference on VehiDE

[CrashSplat (Chileban et al., 2025)](https://arxiv.org/abs/2509.23947) trained YOLO11 on VehiDE's original split:

| Model | Params | Mask mAP50 | Mask mAP50-95 | Split |
| --- | --- | --- | --- | --- |
| YOLO11-l | ~27 M | 0.512 | 0.294 | original (train/val share cars) |
| YOLO11-x | ~62 M | 0.523 | 0.302 | original (train/val share cars) |
| YOLO26s-seg (ours) | 10 M | 0.486 | 0.285 | group-aware (no shared cars) |

The same paper reports 0.758 mask mAP50 on CarDD with YOLO11-l, so VehiDE is the harder dataset.

## Notes on the resolution probe

Evaluating a 640 px model at a larger size also shifts the object scale away from what it saw in training, so this probe cannot rule out a gain from *training* at 1024 px. It is still informative: training used scale augmentation of ±50%, so 800 px is within the seen range, and scratch AP did not improve with 56% more pixels. Scratch errors are therefore more likely driven by label ambiguity than by resolution. Training at 1024 px is deferred until an error analysis separates missed scratches from boundary disagreement.

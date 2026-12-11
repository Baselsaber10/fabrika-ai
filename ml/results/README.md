# Results

All numbers are on the group-aware **validation** split (1,364 images) unless the file name says `test`.
The test split stays untouched until the final model is chosen.

| File | Run |
| --- | --- |
| `screening_2026-12-10.csv` | YOLOv8s / YOLO11s / YOLO26s-seg, half the train split, 20 epochs, 640 px ([ADR 0003](../../docs/adr/0003-yolo26s-seg-damage-model.md)) |
| `full_yolo26s_640_val.csv` | YOLO26s-seg, full train split (10,897 images), 80 epochs, 640 px, batch 16, seed 42, MuSGD (auto), 6.1 h on one Tesla T4. Mask mAP50-95 0.285, mask mAP50 0.486 |

| `resolution_probe_val.csv` | The 640 px YOLO26s-seg model evaluated at 640, 800 and 1024 px, without retraining. Every class drops at larger sizes; scratches stay flat at 800 px (0.277 vs 0.279 AP50) |
| `product_eval_val.csv` | `evaluate_product.py` on the 640 px model: for each class, the lowest confidence reaching 0.80 precision (IoU 0.3, repair-family level) and the recall at that confidence under every criterion |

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

## Product-level evaluation

At 0.80 precision, the model finds most broken glass (0.79 to 0.90 recall), missing parts (0.69 to 0.81) and punctures (0.50 to 0.68), but only 0.11 to 0.14 of scratches and 0.20 to 0.31 of dents.

Lenient matching (IoMin 0.5) raises scratch recall only from 0.111 to 0.142, so the gap is not boundary disagreement: the model misses most scratches at a confidence high enough to trust. The missed-scratch grid shows labels covering whole damaged regions, near-invisible marks, and clear white scuffs found only below the 0.70 threshold.

Consequence for the product: automatic detection is trusted for severe damage; scratches and dents are offered as suggestions for the user to confirm, and the user can tap any damage the model missed (segmented with SAM). Repair advice comes from the guided questions in every case.

A look at the false-alarm grid (16 scratch predictions above 0.70 with no matching scratch label) suggests that about 10 of the 16 are real damage: unlabelled scratches (one sits inside an assessor's marker circle) or damage labelled as a dent or tear. The model does not predict the marker strokes themselves. VehiDE's scratch labels are incomplete in both directions, so the measured scratch precision is likely an underestimate, and scratch performance must also be measured on an external, cleanly labelled test set.

Known limitation: thin scratches rasterised at 640 px can be one pixel wide, so a one-pixel offset lowers IoU. A small dilation tolerance will be added to the matching.

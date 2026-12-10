# Results

All numbers are on the group-aware **validation** split (1,364 images) unless the file name says `test`.
The test split stays untouched until the final model is chosen.

| File | Run |
| --- | --- |
| `screening_2026-12-10.csv` | YOLOv8s / YOLO11s / YOLO26s-seg, half the train split, 20 epochs, 640 px ([ADR 0003](../../docs/adr/0003-yolo26s-seg-damage-model.md)) |
| `full_yolo26s_640_val.csv` | YOLO26s-seg, full train split (10,897 images), 80 epochs, 640 px, batch 16, seed 42, MuSGD (auto), 6.1 h on one Tesla T4. Mask mAP50-95 0.285, mask mAP50 0.486 |

Precision and recall are at the confidence that maximises F1, as reported by Ultralytics.

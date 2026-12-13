# Results

All numbers are on the group-aware **validation** split (1,364 images) unless the file name says `test`.
The test split stays untouched until the final model is chosen.

| File | Run |
| --- | --- |
| `screening_2026-12-10.csv` | YOLOv8s / YOLO11s / YOLO26s-seg, half the train split, 20 epochs, 640 px ([ADR 0003](../../docs/adr/0003-yolo26s-seg-damage-model.md)) |
| `full_yolo26s_640_val.csv` | YOLO26s-seg, full train split (10,897 images), 80 epochs, 640 px, batch 16, seed 42, MuSGD (auto), 6.1 h on one Tesla T4. Mask mAP50-95 0.285, mask mAP50 0.486 |
| `resolution_probe_val.csv` | The 640 px YOLO26s-seg model evaluated at 640, 800 and 1024 px, without retraining. Every class drops at larger sizes; scratches stay flat at 800 px (0.277 vs 0.279 AP50) |
| `product_eval_val.csv` | `evaluate_product.py` on the 640 px model: for each class, the lowest confidence reaching 0.80 precision (IoU 0.3, repair-family level) and the recall at that confidence under every criterion |
| `joint_vehide_hitl_640_val.csv` | YOLO26s-seg, 9 classes, VehiDE + Humans in the Loop train splits (11,524 images), 60 epochs, 640 px, batch 16, seed 0, 5.3 h on one Tesla T4. Evaluated on each source's val split separately ([ADR 0004](../../docs/adr/0004-add-humans-in-the-loop-data.md)) |
| `joint_product_eval_val.csv` | `evaluate_product.py` on the joint model, per source |
| `joint_region_eval_val.csv` | Region-level evaluation of the joint model per source and repair family: the lowest confidence reaching 0.80 region precision and the region recall there |
| `damage_v1_eval.csv` | Damage model v1: YOLO26s-seg, 9 classes, VehiDE (capture-session split) + Humans in the Loop, 60 epochs, MuSGD lr 0.01, 640 px, 5.1 h on one Tesla T4. Mask AP50 per source on val and test |
| `damage_v1_region_eval_val.csv` | Region-level evaluation of damage model v1 per source and repair family |
| `hitl_only_val.csv` | YOLO26s-seg trained on Humans in the Loop alone (649 images), 100 epochs, AdamW (auto), at 640 px (batch 16) and 1024 px (batch 8) |
| `hitl_only_region_eval_val.csv` | Region-level evaluation of the two Humans in the Loop models: per repair family, the lowest confidence reaching 0.80 region precision and the region recall there |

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

## Joint training with Humans in the Loop

Adding the Humans in the Loop images (649 train images, 5.6% of the training set) left VehiDE unchanged: mask mAP50 0.483 vs 0.486 and scratch AP50 0.286 vs 0.279, after 60 instead of 80 epochs. Scratch recall at 0.80 precision is still 0.11 to 0.14.

On the Humans in the Loop val split (81 images, 962 instances), the model barely works: mask mAP50 0.163, scratch 0.055, paint damage 0.039, corrosion 0.022. The product evaluation shows it misses 340 of 346 scratches and makes only 4 false alarms, so it is not firing on these images rather than drawing the wrong shapes. Candidate causes, to be separated by experiment:

1. **Imbalance**: the source is 5.6% of training images, and its photos (whole cars, small damage) differ from VehiDE's close-ups.
2. **Scale**: damage in whole-car photos of about 800 x 600 px is small; thin scratches lose detail at 640 px.
3. **Label style**: VehiDE outlines scratches as wide regions, Humans in the Loop as thin lines, so the two sources teach different shapes for the same class.
4. **Difficulty**: the labels may be hard to learn at all at this data size.

Next experiment: train on Humans in the Loop alone at 640 and 1024 px. A single-source model removes causes 1 and 3; comparing the two sizes isolates cause 2.

The merge dropped 22 VehiDE training images whose perceptual hash matched another image. All dropped copies were in train, so each had a match in a val or test split (or a second train copy). They are checked by eye before the next run.

### What the error grids show

The Humans in the Loop error grids explain much of the low score. Annotators outlined every small mark on a scuffed panel as its own polygon, so one damaged area holds many tiny labels, often only a few pixels wide at 640 px. The model draws one outline over the damaged area, which matches none of the small polygons, and per-instance metrics count every fragment as missed. All 4 scratch false alarms on this source are real scratches inside or next to labelled damage.

On VehiDE the opposite happens: many scratch false alarms are tight outlines of real scratches inside a wide label region, or unlabelled scratches.

For the product, a damaged area found is what counts, not the number of marks. `evaluate_product.py` now also reports region-level precision and recall per repair family: marks of one family within a few pixels are merged into one area, and an area is found when any prediction of the same family touches it.

## Humans in the Loop alone: 640 vs 1024 px

| Mask AP50 on Humans in the Loop val | Joint model | Alone, 640 px | Alone, 1024 px |
| --- | --- | --- | --- |
| all | 0.163 | 0.171 | 0.168 |
| scratch | 0.055 | 0.075 | 0.054 |
| paint damage | 0.039 | 0.017 | 0.018 |
| dent | 0.177 | 0.160 | 0.163 |

Training on this source alone barely changes the result, so neither its small share of the joint training set nor the different scratch style of VehiDE is the main cause. Training at 1024 px changes nothing either; most of these photos are about 800 x 600 px, so 1024 px only upscales them.

At region level, with 0.80 precision, the models find 44 to 53% of dented areas and 60 to 66% of areas with structural damage, but only 13 to 19% of paint-damage areas. The missed-scratch grid shows no prediction at all near most missed marks, many of which are barely visible at this resolution, and overlapping, fragmented outlines on scuffed panels.

Conclusion: with the open data available, the instance model will not find light paint damage reliably, at any of the measured scales or data mixes. This confirms the product design in [ADR 0004](../../docs/adr/0004-add-humans-in-the-loop-data.md): severe damage is reported automatically, dents and scratches are shown as suggestions, and the user marks missed damage by tapping it (segmented with SAM). A dedicated paint-damage model (semantic segmentation on full-resolution tiles, which suits fragmented labels) is a candidate for a later version.

## Joint model at region level

| Repair family | VehiDE regions | VehiDE recall | Humans in the Loop recall |
| --- | --- | --- | --- |
| glass | 183 | 0.93 | - |
| lamp | 287 | 0.69 | - |
| structural (tear, puncture, missing part) | 939 | 0.68 | 0.59 |
| panel (dent) | 524 | 0.50 | 0.55 |
| paint (scratch, paint damage) | 1,412 | 0.32 | 0.08 |
| any damage | 2,348 | 0.76 | 0.62 |

Recall at the lowest confidence that reaches 0.80 region precision. Broken glass, broken lamps and structural damage are found often enough to report automatically; dents are found in about half the cases and paint damage in a third or less, so the app shows those as suggestions and asks the user to mark what it missed.

## Duplicate photos and the VehiDE split

The visual check of the 22 images the merge dropped found:

- 19 copies of one photo. 12 are the same file name with a 6-character hex prefix added (`4ef31503012020_092135image313562.jpg` and `03012020_092135image313562.jpg`); the others carry unrelated names. 7 had their other copy in val or test, a leak the date_time grouping missed because the prefix hid the timestamp. The merge had already removed the training copies, so the joint model never trained on them.
- 1 pair of different photos of the same car taken 6 s apart (`13012020_112755` and `13012020_112801`), which the grouping put in different groups because their timestamps differ.
- 2 false matches: different low-texture photos that share a 64-bit dHash.

Fixes in `prepare_vehide.py` and `image_hash.py`:

- The timestamp is found anywhere in the name, so prefixed copies join their group; chat-app names (`z<13-digit ms>_...`) are read too.
- A group is a capture session: photos at most 120 s apart.
- Copies under any name are detected inside VehiDE, their groups joined and one copy kept.
- A dHash match counts as a copy only if 32 x 32 grayscale thumbnails also agree, which removes the false matches.

The new split differs from the one all results above were measured on, so the next damage model is trained and evaluated on it, and its numbers replace these.

## Damage model v1, first attempt: the optimizer changed silently

Trained on the new VehiDE split (3,236 capture sessions, largest 120 images; 19 copies removed) plus Humans in the Loop, 40 epochs instead of 60 to save time. Region-level recall at 0.80 precision on the VehiDE val split dropped against the joint model: lamp 0.12 (was 0.69), panel 0.31 (0.50), paint 0.22 (0.32), structural 0.56 (0.68); glass held at 0.92.

The cause is not the epoch count alone. With `optimizer="auto"`, Ultralytics picks MuSGD (lr 0.01) when training runs more than 10,000 iterations (counted per nominal batch of 64) and AdamW with a small fitted learning rate otherwise. 60 epochs gave 10,800 iterations and MuSGD; 40 epochs gave 7,200 and AdamW (lr 0.00077). Two things changed at once, so this run is discarded. Training scripts now set the optimizer explicitly: `optimizer="MuSGD", lr0=0.01, momentum=0.9, warmup_bias_lr=0.0`, which is what `auto` chose for the earlier runs.

## Damage model v1

Same training settings as the joint model (MuSGD, lr 0.01, 60 epochs), on the capture-session split.

| Mask AP50, VehiDE | Joint model, old split (val) | v1, session split (val) | v1, session split (test) |
| --- | --- | --- | --- |
| all | 0.483 | 0.427 | 0.418 |
| scratch | 0.286 | 0.250 | 0.257 |
| dent | 0.278 | 0.181 | 0.224 |
| tear | 0.312 | 0.270 | 0.274 |
| puncture | 0.535 | 0.431 | 0.455 |
| missing part | 0.690 | 0.597 | 0.647 |
| glass broken | 0.782 | 0.809 | 0.729 |
| lamp broken | 0.496 | 0.448 | 0.337 |

With the same settings, the score on VehiDE fell from 0.483 to 0.427, and val and test now agree (0.427 and 0.418). The cause is leakage in the old split. Grouping by the exact second put almost every photo in a group of its own, so the photos of one car, taken seconds apart, were spread across train, val and test. `check_split_leakage.py` on the old manifest: 1,153 of 1,364 val images (84.5%) and 1,177 of 1,363 test images (86.4%) share a capture session (photos at most 120 s apart) with training images. A session can occasionally chain two cars shot back to back, so this is an upper bound on same-car leakage, but the size of the drop matches it. The published 51.2 for YOLO11-l used VehiDE's original split, which leaks more.

Region level at 0.80 precision on VehiDE val: glass 0.91, any damage 0.74, structural 0.54, lamp 0.39, panel 0.27, paint 0.27. These are the thresholds and recalls the app starts from.

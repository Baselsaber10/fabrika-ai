# ADR 0004 — Add the Humans in the Loop dataset and two classes for minor damage

- **Status:** Accepted
- **Date:** 2026-12-11

## Context

The YOLO26s-seg model trained on VehiDE finds most severe damage but few scratches and dents at a trustworthy confidence: at 0.80 precision it recalls 0.11 to 0.14 of scratches and 0.20 to 0.31 of dents (see [`ml/results/`](../../ml/results/README.md)). Lenient matching barely helps, and the error grids show why: VehiDE outlines scratches as wide regions, labels some faint marks and misses others. Minor damage is the core use case of the app.

The Humans in the Loop dataset (CC0) has 814 whole-car photos with 9,084 tightly drawn polygons, including 3,242 scratches, 1,356 paint chips, 337 flaking areas and 277 corrosion areas, plus car-part labels on 441 of the images.

## Decision

- Add the Humans in the Loop damage labels to training.
- Extend the unified classes from 7 to 9 with `paint_damage` (paint chip, flaking) and `corrosion`.
- Map its "Broken part" and "Cracked" to `tear`, which now covers torn, cracked or broken panels; all three share the structural repair family.
- Keep each source's own split and evaluate each source separately (`data_<source>.yaml`), so a gain on one source cannot hide a loss on the other.

## Consequences

- The two sources outline scratches differently (VehiDE regions, Humans in the Loop lines). The per-source evaluation shows whether training on both helps or confuses the model.
- Humans in the Loop images are whole cars at about 800 x 600 px, so its damages are small; it complements VehiDE's close-ups.
- Its images have no capture-time names, so they are split at random; duplicates across sources are removed by image hash.
- Product decision recorded alongside: severe damage is reported automatically, scratches and dents at medium confidence are shown as suggestions for the user to confirm, and the user can tap any missed damage (segmented with SAM).

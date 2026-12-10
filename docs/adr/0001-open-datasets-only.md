# ADR 0001 — Train only on openly licensed datasets, with VehiDE as the primary source

- **Status:** Accepted
- **Date:** 2026-12-10

## Context

The model needs instance-segmentation masks of car damage. The best-known dataset, CarDD (4,000 images, 6 classes), is licensed for research only, requires sending a signed form to its authors, and gives no response time. Many datasets on Roboflow Universe are small, inconsistently labelled, and some are re-uploads of CarDD under a CC BY label they cannot grant.

The project is public on GitHub and its weights will be published, so every training image needs a license that allows that.

## Decision

- Use **VehiDE** (13,945 images, Apache 2.0) as the primary training set.
- Add Roboflow datasets only when their license is explicit (CC BY 4.0) and they cover a class VehiDE lacks, such as corrosion.
- Do not use CarDD or any copy of it.
- Record every source, license and citation in [DATA_SOURCES.md](../DATA_SOURCES.md).

## Alternatives considered

| Option | Why not |
| --- | --- |
| CarDD | Restricted license, access depends on an approval with no stated timeline |
| Collect and label our own photos | Not feasible for this project's time and resources |
| Roboflow datasets only | Smaller, noisier, and harder to verify |

## Consequences

- Training can start immediately, with no approval to wait for.
- VehiDE's annotations are in VIA format and need a conversion script to YOLO-seg.
- VehiDE's class names must be mapped to the project's unified classes and checked by eye in the first data exploration.

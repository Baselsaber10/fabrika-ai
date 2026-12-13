# ADR 0005 — The user picks the damaged part in v1; the model estimates the damage

- **Status:** Accepted
- **Date:** 2026-12-13

## Context

The app's main user is a driver who was just hit in the street and needs a repair cost estimate to agree compensation on the spot. A panel beater's estimate depends on the damaged part (bumper, door, front fender, rear quarter panel...), on how large the damage is, on whether it reaches inside (in Egyptian workshops: *dawakhel* vs *khawareg*), and on the car.

The open car-part datasets do not cover the parts that matter most for cost. Ultralytics Carparts-seg (3,833 images, CC BY 4.0) has no front fender or rear quarter panel, and the rear quarter panel is welded to the body and is the most expensive to repair. Humans in the Loop has both, but on 441 images only. Merging them would teach the model that fenders are background.

## Decision

- **Part:** in v1 the user taps the damaged part on a car diagram. They stand next to the car, so this takes seconds and is exact.
- **Damage type, extent and size:** from the damage model. The app asks for a photo with the whole part in the frame, so the damage area relative to the image approximates its share of the part; this maps to the panel beater's levels (small, medium, large), pre-filled for the user to confirm or change.
- **Inside or outside damage:** from two questions for doors (was the door open; is the dent visible from inside) and a photo from inside, as a panel beater would ask for.
- **Car:** make, model and year entered by the user.
- **v2:** a car-part segmentation model proposes the part and measures the damage against the real part outline; the user confirms.

## Consequences

- v1 ships without a part model, and the most cost-relevant parts are never misread.
- Size from one photo is approximate, because the camera distance is unknown. Level boundaries are calibrated against panel beaters' judgements of real photos.
- The API takes the part and car from the client alongside the image.

# Data Sources

Fabrika AI uses only openly licensed data. No dataset files are stored in this repository; they are downloaded in the training notebooks.

Every source passes the same checks before it is used:

1. The license is stated explicitly on the source page. No license, no use.
2. It is not a re-upload of a restricted dataset (for example, copies of CarDD re-labelled as CC BY on third-party sites).
3. Duplicate images across sources are removed with perceptual hashing, so no image appears in both train and test.
4. A sample of 50 images is reviewed by eye before merging.

## Primary

### VehiDE — Vehicle Damage Detection dataset

- **Source:** [Kaggle](https://www.kaggle.com/datasets/hendrichscullen/vehide-dataset-automatic-vehicle-damage-detection) (the location given in the authors' paper)
- **License:** Apache License 2.0
- **Content:** 13,945 high-resolution images of damaged cars, 32,000+ annotated damage instances, polygon masks in VIA (VGG Image Annotator) JSON format
- **Use:** main training data for the damage segmentation model
- **Citation:**
  N. T. Huynh, N. N. D. Tran, A. T. Huynh, V.-D. Hoang, and H. D. Nguyen. *VehiDE Dataset: New dataset for Automatic Vehicle Damage Detection in Car Insurance.* Proceedings of the 15th International Conference on Knowledge and Systems Engineering (KSE), 2023.

### Car Parts and Car Damages — Humans in the Loop

- **Source:** [Humans in the Loop](https://humansintheloop.org/resources/datasets/car-parts-and-car-damages-dataset/); downloaded from the public copy [DrBimmer/car-parts-and-damage-dataset](https://huggingface.co/datasets/DrBimmer/car-parts-and-damage-dataset) on Hugging Face
- **License:** CC0 1.0 (public domain), as dedicated by Humans in the Loop
- **Content:** 814 images of whole cars with 9,084 tightly drawn damage polygons in Supervisely format (scratch, paint chip, flaking, dent, broken part, cracked, missing part, corrosion); 441 of them also carry car-part polygons (21 parts)
- **Use:** adds tightly outlined scratches and the paint-damage and corrosion classes that VehiDE lacks
- **Note:** in the Hugging Face copy the two folder names are swapped; `prepare_hitl.py` finds the damage folder by its classes
- **Credit:** annotated by trainees of Beetroot Academy during a Humans in the Loop pilot

## Candidates (under review)

| Dataset | Task | License | Planned use |
| --- | --- | --- | --- |
| [car-damage-segmentation](https://universe.roboflow.com/car-damage-ymlgz/car-damage-segmentation-v07lz) | Instance segmentation, 750 images (scratch, dent) | CC BY 4.0 | More scratches and dents, after a provenance check |
| [Car-Damage — cardamage](https://universe.roboflow.com/cardamage-fvhwg/car-damage-f7gsv) | Instance segmentation, 908 images (dent, scratch, rust, smash, spot) | CC BY 4.0 | Rust and minor damage, after a provenance check |
| [Car paint damage detection](https://universe.roboflow.com/vasu-bhatia-q13xa/car-paint-damage-detection-umg7o) | Object detection, 475 images (paint crack, rust, PDR dent) | to check | Boxes converted to masks with SAM |
| [Carparts-seg — Ultralytics](https://docs.ultralytics.com/datasets/segment/carparts-seg/) | Instance segmentation (23 car parts) | AGPL-3.0 | Car-part model (v2) |

## Excluded

| Dataset | Reason |
| --- | --- |
| CarDD and its re-uploads | Research-only license |
| Roboflow "car damage" (car-segmentation-iq9jj) and "Car Damages Kaggle" | Copies of the Humans in the Loop dataset, which is used from its source |
| Roboflow "car damage 4 classes" (2,530 images), "Car Damage Detection v1" (13,150 images) | Same six classes as CarDD; likely contain CarDD images |

This list is updated whenever a source is added or dropped.

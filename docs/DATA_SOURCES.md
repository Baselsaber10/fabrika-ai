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

## Supplementary (under review)

| Dataset | Task | License | Planned use |
| --- | --- | --- | --- |
| [car damage — Car Segmentation](https://universe.roboflow.com/car-segmentation-iq9jj/car-damage-haa6l) | Instance segmentation | CC BY 4.0 | Corrosion (rust) class, which VehiDE lacks |
| [Damaged Cars V2 — ScratchSCN](https://universe.roboflow.com/scratchscn/damaged-cars-v2) | Instance segmentation | CC BY 4.0 | Extra paint-damage examples |
| [Carparts-seg — Ultralytics](https://docs.ultralytics.com/datasets/segment/carparts-seg/) | Instance segmentation (23 car parts) | AGPL-3.0 | Car-part model (v2) |

This list is updated whenever a source is added or dropped.

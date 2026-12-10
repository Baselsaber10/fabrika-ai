# ml — data and training

- `notebooks/` — data exploration, training, evaluation (run on Colab or Kaggle)
- `scripts/` — VIA→YOLO conversion, dataset merging, de-duplication, ONNX export, CPU benchmark
- `configs/` — class mapping and training settings

## Scripts

| Script | What it does |
| --- | --- |
| `scripts/evaluate_product.py` | Product-level evaluation: precision and recall per class at every confidence, under strict (IoU 0.5), lenient (IoU 0.3) and containment (IoMin 0.5) matching, at class, repair-family and any-damage level; recommends a confidence threshold per class and saves grids of missed damage and false alarms |
| `scripts/prepare_vehide.py` | Merges VehiDE's splits, drops tiny and EXIF-rotated images, re-splits by capture group (no car in two splits), writes YOLO-seg labels and `data.yaml` |

Run the tests with `pytest ml/tests`.

Datasets and weights are never committed. See [docs/DATA_SOURCES.md](../docs/DATA_SOURCES.md).

Built in **Phase 1**.

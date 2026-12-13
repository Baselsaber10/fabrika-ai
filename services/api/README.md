# services/api — Fabrika AI API

FastAPI service that finds car damage in a photo and turns it into a repair plan.
Stateless: photos are decoded in memory and dropped; metadata (GPS, device, time)
never leaves the decoder.

| Endpoint | What it does |
| --- | --- |
| `POST /v1/analyze` | Multipart `image` (JPEG, PNG or WebP, up to 10 MB). Returns each damage with its class, repair family, confidence, tier (`auto` or `suggested`), share of the photo, size level and outline |
| `POST /v1/advise` | JSON: car, the part the user tapped (ADR 0005), the confirmed damages and any answers. Returns inside or outside damage, repair method, alternatives, whether factory paint is kept, the questions still needed, and a cost range once prices are collected |
| `GET /v1/parts` | The parts the user can pick |
| `GET /v1/health` | Liveness and model version |

## Layout

- `core/` — no web framework: photo decoding (`image_io.py`), ONNX inference matching Ultralytics' predictor (`segmenter.py`), tiers and sizes (`measure.py`), the repair rule engine (`advisor.py`)
- `app/` — FastAPI routes, Pydantic schemas (unknown fields rejected), settings from the environment
- `config/` — data the code reads: thresholds per repair family from the v1 evaluation, parts, prices (empty until collected from panel beaters)

## Run locally

```bash
pip install -e ".[dev]"
pytest
FABRIKA_MODEL_PATH=path/to/damage-v1.onnx uvicorn app.server:app --reload
```

Settings: `FABRIKA_MODEL_PATH`, `FABRIKA_MAX_UPLOAD_MB` (10), `FABRIKA_ALLOWED_ORIGINS` (comma-separated), `FABRIKA_THREADS` (2).

## Deployment

CI builds the container (`Dockerfile`, Python 3.11, versions pinned in `requirements.lock`) and, after the lint, test and image jobs pass on `main`, uploads `services/api` to a private Hugging Face Space with `deploy/push_to_space.py`. The Space builds the image itself and fetches the model from a private model repo, using a read token passed as a Docker build secret, so the token never ends up in an image layer. The container runs as user 1000, with `/docs` off.

GitHub settings: secret `HF_TOKEN` (fine-grained, write access to the Space only) and variable `HF_SPACE_ID` (`owner/name`). Space settings: secret `HF_TOKEN` (fine-grained, read access to the model repo only).

## Model

The service loads `damage-v1.onnx` (YOLO26s-seg, 9 classes, 41.8 MB, SHA-256 in `config/damage_model.yaml`) and refuses any other file, because the thresholds in that config were tuned for this model. The file is not in git; it is published separately with its model card.

Its ONNX output matches Ultralytics' own predictor on the same file: identical classes and scores, mask IoU 0.90 to 0.97.

| CPU threads | Time per photo (810 x 1080) |
| --- | --- |
| 1 | 286 ms |
| 2 | 175 ms |

Measured on 2 vCPUs, like a free Hugging Face CPU Space; a 12 MP phone photo takes about 216 ms, because the photo is downscaled to 640 px first. On a photo with no car (Ultralytics' bus sample) the model makes one suggestion (missing part, 0.24); suggestions need the user's confirmation, and `suggest_conf` will be tuned on real photos.

Real-model tests: `FABRIKA_TEST_MODEL=/path/to/damage-v1.onnx pytest`.

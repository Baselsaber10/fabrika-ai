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

- `core/` — no web framework: photo decoding (`image_io.py`), ONNX inference matching Ultralytics' predictor (`segmenter.py`, with `resize.py`), tiers, sizes and outlines (`measure.py`), the repair rule engine (`advisor.py`)
- `app/` — FastAPI routes, Pydantic schemas (unknown fields rejected), settings from the environment
- `config/` — data the code reads: thresholds per repair family from the v1 evaluation, parts, prices (empty until collected from panel beaters)

## Run locally

```bash
pip install -r requirements.lock pytest httpx && pip install --no-deps -e .
pytest
FABRIKA_MODEL_PATH=path/to/damage-v1.onnx uvicorn app.server:app --reload
```

Settings: `FABRIKA_MODEL_PATH`, `FABRIKA_API_KEY`, `FABRIKA_MAX_UPLOAD_MB` (10), `FABRIKA_ALLOWED_ORIGINS` (comma-separated), `FABRIKA_THREADS` (2), `FABRIKA_DOCS` (true).

## Deployment

The API runs as a Python Vercel Function (Hobby plan, region `fra1`, 1 vCPU, 2 GB). Hugging Face Docker Spaces now require a paid plan, and Render's free tier (0.1 CPU, a minute to wake) is too slow for a driver standing in the street.

CI deploys after the lint, test and image jobs pass on `main`: it downloads the model from a private Hugging Face model repo, checks its SHA-256 (`deploy/fetch_model.py`), then runs `vercel build` and `vercel deploy --prebuilt`, and finally calls `/v1/health`. The model never enters git. The bundle is about 231 MB, under the standard 250 MB function limit, so nothing is installed on the first request; OpenCV was replaced by a NumPy resize that matches it (`core/resize.py`) and `contourpy` for outlines, which saved over 150 MB.

Every route except `/v1/health` requires the `X-API-Key` header (`FABRIKA_API_KEY`), which only the frontend server holds. Photos sent to a Vercel Function must be under 4.5 MB, so the frontend downscales them first.

GitHub settings: secrets `VERCEL_TOKEN` and `HF_TOKEN` (fine-grained, read access to the model repo only); variables `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` and `API_URL`.

Measured on the live API (2026-12-13), from a client in the US, so each request also crossed the Atlantic (about 0.25 s round trip):

| Request | Total time |
| --- | --- |
| First request after idle (cold start, model load) | about 3.5 s |
| `/v1/analyze`, 810 x 1080 photo | 1.3 to 1.6 s |
| `/v1/analyze`, 12 MP photo (2.4 MB) | 2.9 s |

The deployed API returns the same JSON as a local run on the same photo. A photo above 4.5 MB is refused by Vercel itself with a plain-text `413 FUNCTION_PAYLOAD_TOO_LARGE`, not with the API's JSON error. onnxruntime's usage telemetry is switched off (`ORT_DISABLE_TELEMETRY`).

The `Dockerfile` (Python 3.12, `requirements.lock` exported from `uv.lock`) is built by CI on every push, so the same API can move to any container host.

## Model

The service loads `damage-v1.onnx` (YOLO26s-seg, 9 classes, 41.8 MB, SHA-256 in `config/damage_model.yaml`) and refuses any other file, because the thresholds in that config were tuned for this model. The file is not in git; it is published separately with its model card.

Its ONNX output matches Ultralytics' own predictor on the same file: the same detections and classes, confidences within 0.013, mask IoU 0.91 to 0.99 (checked on the damage model and on the COCO model).

| CPU threads | Time per photo (810 x 1080) |
| --- | --- |
| 1 | 286 ms |
| 2 | 175 ms |

Measured locally on 2 vCPUs; a 12 MP phone photo takes about 216 ms, because the photo is downscaled to 640 px first. On a photo with no car (Ultralytics' bus sample) the model makes one suggestion (missing part, 0.24); suggestions need the user's confirmation, and `suggest_conf` will be tuned on real photos.

Real-model tests: `FABRIKA_TEST_MODEL=/path/to/damage-v1.onnx pytest`.

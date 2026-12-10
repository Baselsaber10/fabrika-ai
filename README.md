# Fabrika AI

> **Is your car still factory-original?**
>
> *Fabrika* is what Egyptian drivers call a car that still wears its original factory paint.

Fabrika AI is a mobile-first web app that inspects car body damage from a single phone photo. It finds each defect, measures how big it is relative to the car, asks a couple of quick questions the photo can't answer, and recommends the repair method that **preserves the factory paint** — from DIY polishing to paintless dent repair to a body shop.

> **Status:** early development (Phase 0 — project setup). See the [roadmap](#roadmap).

---

## Why

Most drivers can't tell a clear-coat scratch that polishes out from damage that needs repainting. They either pay for repairs they don't need and lose the original paint, or ignore damage that matters (a shattered windshield, a broken lamp). Fabrika gives a fast, honest first opinion — and says *"not sure, show it to a technician"* when it isn't confident.

## How it works

1. **Quality gate** — rejects blurry, dark or glare-heavy photos with a specific tip to retake them.
2. **Car detection** — confirms there is a car in the photo and gets its mask as a size reference.
3. **Damage segmentation** — a YOLO segmentation model finds each defect (type, confidence, mask).
4. **Measurement** — damage area is computed relative to the car (and, in v2, relative to the damaged part: door, bumper, hood…).
5. **Guided questions** — e.g. the fingernail test for scratch depth, or whether the paint around a dent is cracked.
6. **Rule engine** — a transparent, tested, source-cited rule set turns all of the above into a severity score and a repair plan. When in doubt, it recommends a professional inspection.

## Architecture

```
Phone browser ──HTTPS──▶ Next.js on Vercel ──HF token──▶ FastAPI on a private Hugging Face Space
 (resize, strip EXIF)     (rate limit, proxy)              (quality gate → ONNX models → rule engine)
```

The browser never talks to the model API directly. Images are processed in memory and never stored.

## Tech stack

| Layer | Tools |
| --- | --- |
| Models | Ultralytics YOLO-seg (v8 / 11 / 26 compared), exported to ONNX |
| Backend | Python, FastAPI, Pydantic, ONNX Runtime, OpenCV, Docker |
| Frontend | Next.js, TypeScript, Tailwind CSS, next-intl (Arabic RTL + English) |
| Deployment | Vercel (web), Hugging Face Spaces (API), Hugging Face Hub (weights) |
| Quality | pytest, ruff, mypy, vitest, gitleaks, GitHub Actions |

## Repository structure

```
fabrika-ai/
├── apps/web/        # Next.js frontend
├── services/api/    # FastAPI inference service + rule engine
├── ml/              # data preparation, training notebooks, export scripts
├── docs/            # architecture decision records, data sources, model card
└── .github/         # CI workflows
```

## Roadmap

- [ ] **Phase 0** — repository, tooling, data licensing
- [ ] **Phase 1** — data merge & cleaning, model training and comparison, ONNX export
- [ ] **Phase 2** — FastAPI backend, rule engine, tests, Docker, deploy
- [ ] **Phase 3** — Next.js frontend, security hardening → **v1 live**
- [ ] **Phase 4** — car-part segmentation, real-photo evaluation, PDF report
- [ ] **Phase 5** — multi-angle inspection, natural-language explanations

## Data

Only openly licensed data is used. Datasets are **not** stored in this repository. See [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) for every source, its license and its attribution.

## Disclaimer

Fabrika AI gives an AI-assisted preliminary assessment. It does not replace an in-person inspection by a qualified technician.

## License

[GNU AGPL-3.0](LICENSE). If you run a modified version as a web service, you must make its source code available to its users.

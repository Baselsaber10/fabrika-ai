# ADR 0006 — Run the API as a Vercel Function, not a Hugging Face Space

- **Status:** Accepted (replaces the hosting part of ADR 0002)
- **Date:** 2026-12-13

## Context

ADR 0002 put the FastAPI service on a private Hugging Face Docker Space on the free CPU tier. Hugging Face now requires a paid plan (PRO, $9 a month) to create Docker or Gradio Spaces; creating ours failed with that message. Render's free web service has 0.1 CPU and takes about a minute to wake after 15 idle minutes, too slow for a driver who was just hit and wants an estimate on the spot.

Vercel, which hosts the frontend, runs Python ASGI apps as Functions on the free Hobby plan: 1 vCPU and 2 GB, up to 500 MB per Python function, request bodies up to 4.5 MB.

## Decision

- Deploy `services/api` as its own Vercel project, region `fra1` (closest to Egypt), from CI with `vercel build` and `vercel deploy --prebuilt`.
- CI downloads the model from the private Hugging Face model repo and checks its SHA-256 before building; the model never enters git.
- Remove OpenCV (over 100 MB) so the bundle stays under the standard 250 MB limit and every dependency ships in the bundle: a NumPy bilinear resize matching `cv2.resize`, and `contourpy` for outlines. Results still match Ultralytics' predictor.
- Protect every route except `/v1/health` with an `X-API-Key` shared with the frontend server only.
- Keep the Dockerfile, built by CI on every push, so the API can move to any container host.

## Consequences

- No hosting cost. The first request after an idle period pays a cold start (loading the libraries and the model).
- The frontend must downscale photos below 4.5 MB before upload, which it does anyway for speed and privacy.
- One platform for the site and the API: fewer accounts and secrets.

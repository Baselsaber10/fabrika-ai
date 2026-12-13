# ADR 0002 — Next.js frontend and FastAPI backend instead of a single Streamlit app

- **Status:** Accepted; hosting superseded by [ADR 0006](0006-api-on-vercel.md)
- **Date:** 2026-12-10

## Context

The app is used on a phone, next to a car, often with one hand. It needs a real camera flow, Arabic right-to-left layout, interactive damage masks, and a model service that is not exposed to the public internet.

## Decision

- **Frontend:** Next.js on Vercel. It renders the UI and runs a small server-side proxy that rate-limits requests and holds the API token.
- **Backend:** FastAPI on a private Hugging Face Space. It runs the quality gate, the ONNX models and the rule engine.
- All domain logic lives in `services/api/core/`, independent of FastAPI, so it can be tested on its own.

## Alternatives considered

| Option | Why not |
| --- | --- |
| Streamlit | Weak mobile camera input, limited control over layout and RTL, model exposed with the UI |
| Gradio only | Good for a model demo, not for a product-style mobile experience |
| One Next.js app calling the model directly | Needs Python for the models; would expose the model endpoint |

## Consequences

- Two deployments to maintain instead of one.
- The model API can be swapped or scaled without touching the UI.
- A Gradio demo can still be added as a separate public Space to showcase the model.

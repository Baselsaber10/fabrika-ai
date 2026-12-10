# services/api — FastAPI inference service

- `app/` — HTTP layer: routers, Pydantic schemas, settings, security checks
- `core/` — domain logic with no FastAPI dependency: preprocessing, quality gate, ONNX models, measurement, rule engine

Built in **Phase 2**.

"""FastAPI application: POST /v1/analyze, POST /v1/advise, GET /v1/parts, GET /v1/health.

The service is stateless: photos are decoded in memory, analysed and dropped.
Nothing is written to disk or logged except counts and timings.
"""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import asdict
from typing import Callable

import numpy as np
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.schemas import (
    AdviseRequest,
    AdviseResponse,
    AnalyzeResponse,
    Health,
    PartOut,
)
from app.settings import Settings
from core.advisor import Answers, DamageInput, advise, load_parts, load_pricing
from core.image_io import InvalidImage, decode_image
from core.measure import DamageConfig, to_damages
from core.segmenter import Detection

log = logging.getLogger("fabrika.api")
SegmentFn = Callable[[np.ndarray], list[Detection]]


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status, content={"error": {"code": code, "message": message}}
    )


def create_app(
    settings: Settings | None = None, segment: SegmentFn | None = None
) -> FastAPI:
    settings = settings or Settings()
    damage_cfg = DamageConfig.load(settings.damage_config)
    parts = load_parts(settings.parts_config)
    pricing = load_pricing(settings.pricing_config)
    if segment is None:
        from core.segmenter import Segmenter  # loads onnxruntime only when serving

        if damage_cfg.model_sha256:
            digest = hashlib.sha256(settings.model_path.read_bytes()).hexdigest()
            if digest != damage_cfg.model_sha256:
                raise RuntimeError(
                    f"{settings.model_path} is not the model damage_model.yaml was tuned for"
                )
        segment = Segmenter(settings.model_path, threads=settings.threads)

    app = FastAPI(title="Fabrika AI", version="0.1.0", docs_url="/docs", redoc_url=None)
    if settings.allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.allowed_origins,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        return error(exc.status_code, "http_error", str(exc.detail))

    @app.get("/v1/health", response_model=Health)
    def health() -> Health:
        return Health(
            status="ok", model_loaded=True, model_version=damage_cfg.model_version
        )

    @app.get("/v1/parts", response_model=list[PartOut])
    def list_parts() -> list[PartOut]:
        return [PartOut(**asdict(p)) for p in parts.values()]

    @app.post("/v1/analyze", response_model=AnalyzeResponse)
    async def analyze(image: UploadFile = File(...)) -> AnalyzeResponse | JSONResponse:
        data = await image.read(settings.max_upload_bytes + 1)
        if len(data) > settings.max_upload_bytes:
            return error(413, "too_large", "The photo is larger than the upload limit.")
        try:
            rgb = decode_image(data)
        except InvalidImage as exc:
            return error(422, "invalid_image", str(exc))
        started = time.perf_counter()
        damages = to_damages(segment(rgb), damage_cfg)
        log.info(
            "analyze: %d damages in %.0f ms",
            len(damages),
            1000 * (time.perf_counter() - started),
        )
        h, w = rgb.shape[:2]
        return AnalyzeResponse(
            model_version=damage_cfg.model_version,
            width=w,
            height=h,
            damages=[asdict(d) for d in damages],
        )

    @app.post("/v1/advise", response_model=AdviseResponse)
    def advise_route(body: AdviseRequest) -> AdviseResponse | JSONResponse:
        part = parts.get(body.part)
        if part is None:
            return error(422, "unknown_part", "Pick a part from GET /v1/parts.")
        result = advise(
            part,
            [DamageInput(d.family, d.size_level) for d in body.damages],
            Answers(**body.answers.model_dump()),
            pricing,
        )
        return AdviseResponse(**asdict(result))

    return app

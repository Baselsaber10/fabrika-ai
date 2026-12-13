"""Settings read from the environment (see .env.example at the repo root)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


@dataclass(frozen=True)
class Settings:
    model_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("FABRIKA_MODEL_PATH", "models/damage-v1.onnx")
        )
    )
    damage_config: Path = CONFIG_DIR / "damage_model.yaml"
    parts_config: Path = CONFIG_DIR / "parts.yaml"
    pricing_config: Path = CONFIG_DIR / "pricing.yaml"
    max_upload_bytes: int = field(
        default_factory=lambda: int(os.getenv("FABRIKA_MAX_UPLOAD_MB", "10"))
        * 1024
        * 1024
    )
    allowed_origins: list[str] = field(
        default_factory=lambda: [
            o for o in os.getenv("FABRIKA_ALLOWED_ORIGINS", "").split(",") if o
        ]
    )
    threads: int = field(default_factory=lambda: int(os.getenv("FABRIKA_THREADS", "2")))
    # Shared secret the frontend server sends in X-API-Key; empty disables the check
    api_key: str = field(default_factory=lambda: os.getenv("FABRIKA_API_KEY", ""))
    # Interactive API docs at /docs; set FABRIKA_DOCS=false in production
    enable_docs: bool = field(
        default_factory=lambda: os.getenv("FABRIKA_DOCS", "true").lower() == "true"
    )

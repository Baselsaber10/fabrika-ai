"""Download the damage model for a deploy and check it is the one the config expects.

Needs HF_TOKEN with read access to the private model repo. Fails if the file's
SHA-256 differs from config/damage_model.yaml, so a wrong model never ships.
"""

from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

import yaml
from huggingface_hub import hf_hub_download

API_DIR = Path(__file__).resolve().parents[1]
REPO = os.getenv("MODEL_REPO", "baselsaber01/fabrika-damage-v1")
REVISION = os.getenv("MODEL_REVISION", "main")


def main() -> int:
    expected = yaml.safe_load((API_DIR / "config/damage_model.yaml").read_text())[
        "model_sha256"
    ]
    path = Path(
        hf_hub_download(
            REPO,
            "damage-v1.onnx",
            revision=REVISION,
            token=os.environ["HF_TOKEN"],
            local_dir=API_DIR / "models",
        )
    )
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        print(f"{path} has SHA-256 {digest}, expected {expected}")
        return 1
    print(f"Fetched {path.name} ({path.stat().st_size / 1e6:.1f} MB), checksum OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

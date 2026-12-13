"""Runs only with a real model: FABRIKA_TEST_MODEL=/path/to/damage-v1.onnx pytest."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings
from tests.conftest import photo_bytes

MODEL = os.getenv("FABRIKA_TEST_MODEL")
pytestmark = pytest.mark.skipif(not MODEL, reason="set FABRIKA_TEST_MODEL to run")


def test_api_runs_the_real_model_end_to_end():
    client = TestClient(create_app(Settings(model_path=Path(MODEL))))
    r = client.post(
        "/v1/analyze", files={"image": ("car.jpg", photo_bytes(), "image/jpeg")}
    )
    assert r.status_code == 200
    assert r.json()["model_version"].startswith("damage-v1")


def test_a_different_model_file_is_refused(tmp_path):
    other = tmp_path / "other.onnx"
    other.write_bytes(Path(MODEL).read_bytes()[:-1] + b"\0")
    with pytest.raises(RuntimeError, match="not the model"):
        create_app(Settings(model_path=other))

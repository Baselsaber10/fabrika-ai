"""Runs evaluate_product.py end to end with a stub model in place of Ultralytics."""

import csv
import subprocess
import sys
import textwrap
from pathlib import Path

import yaml
from PIL import Image

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "evaluate_product.py"

# A stub "ultralytics" package: for every image it predicts one dent over the
# labelled dent (score 0.9) and one scratch where nothing is labelled (score 0.7).
STUB = textwrap.dedent(
    """
    import numpy as np

    class _List(list):
        def tolist(self):
            return list(self)

    class _Boxes:
        def __init__(self, cls, conf):
            self.cls, self.conf = _List(cls), _List(conf)

    class _Masks:
        def __init__(self, xy):
            self.xy = xy

    class _Result:
        def __init__(self):
            self.orig_shape = (300, 400)
            self.masks = _Masks([
                np.array([[50, 50], [150, 50], [150, 150], [50, 150]], dtype=float),
                np.array([[300, 200], [380, 200], [380, 280], [300, 280]], dtype=float),
            ])
            self.boxes = _Boxes([1, 0], [0.9, 0.7])

    class YOLO:
        def __init__(self, weights):
            pass

        def predict(self, batch, **kwargs):
            return [_Result() for _ in batch]
    """
)


def build_dataset(root: Path, n_images: int = 3) -> Path:
    names = {0: "scratch", 1: "dent", 2: "tear"}
    for split in ("val",):
        (root / "images" / split).mkdir(parents=True)
        (root / "labels" / split).mkdir(parents=True)
        for i in range(n_images):
            Image.new("RGB", (400, 300), "gray").save(
                root / "images" / split / f"img{i}.jpg"
            )
            # One dent exactly where the stub predicts it, one tear the stub never finds.
            dent = "1 0.125 0.1667 0.375 0.1667 0.375 0.5 0.125 0.5"
            tear = "2 0.05 0.7 0.2 0.7 0.2 0.9 0.05 0.9"
            (root / "labels" / split / f"img{i}.txt").write_text(f"{dent}\n{tear}\n")
    data = {
        "path": str(root),
        "train": "images/val",
        "val": "images/val",
        "names": names,
    }
    data_yaml = root / "data.yaml"
    data_yaml.write_text(yaml.safe_dump(data))
    return data_yaml


def test_end_to_end_with_stub_model(tmp_path):
    stub_dir = tmp_path / "stub" / "ultralytics"
    stub_dir.mkdir(parents=True)
    (stub_dir / "__init__.py").write_text(STUB)
    data_yaml = build_dataset(tmp_path / "data")
    out_dir = tmp_path / "out"

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--weights",
            "stub.pt",
            "--data",
            str(data_yaml),
            "--out-dir",
            str(out_dir),
            "--device",
            "cpu",
            "--vis-classes",
            "scratch",
            "tear",
        ],
        capture_output=True,
        text=True,
        env={"PYTHONPATH": str(tmp_path / "stub"), "PATH": ""},
    )
    assert result.returncode == 0, result.stderr

    with open(out_dir / "precision_recall.csv") as f:
        rows = list(csv.DictReader(f))

    def row(key, cls, conf):
        return next(
            r
            for r in rows
            if r["key"] == key and r["class"] == cls and float(r["conf"]) == conf
        )

    assert float(row("iou50/class", "dent", 0.5)["precision"]) == 1.0
    assert float(row("iou50/class", "dent", 0.5)["recall"]) == 1.0
    assert (
        float(row("iou50/class", "scratch", 0.5)["precision"]) == 0.0
    )  # pure false alarm
    assert float(row("iou50/class", "tear", 0.5)["recall"]) == 0.0  # never found

    thresholds = yaml.safe_load((out_dir / "thresholds.yaml").read_text())
    assert thresholds["classes"]["dent"]["reliable"] is True
    assert (out_dir / "errors" / "scratch_false_alarms.jpg").exists()
    assert (out_dir / "errors" / "tear_missed.jpg").exists()
    assert "Region level" in result.stdout
    region = yaml.safe_load((out_dir / "region_thresholds.yaml").read_text())
    assert set(region["families"]) >= {"paint", "panel", "structural", "any"}

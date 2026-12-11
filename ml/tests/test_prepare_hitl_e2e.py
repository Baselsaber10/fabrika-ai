"""Runs prepare_hitl.py on a tiny fake Supervisely export shaped like the real one."""

import csv
import json
import subprocess
import sys
from pathlib import Path

import yaml
from PIL import Image

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare_hitl.py"

DAMAGE_CLASSES = ["Scratch", "Paint chip", "Flaking", "Dent", "Corrosion", "Cracked"]
PART_CLASSES = ["Hood", "Front-door"]


def polygon(title, pts):
    return {"classTitle": title, "geometryType": "polygon", "points": {"exterior": pts}}


def build_fake_export(root: Path, n_images: int = 20) -> None:
    # As in the public copy, the damage labels sit in the folder named "Car parts dataset".
    damage, parts = root / "Car parts dataset", root / "Car damages dataset"
    for folder, classes in ((damage, DAMAGE_CLASSES), (parts, PART_CLASSES)):
        (folder / "File1" / "ann").mkdir(parents=True)
        (folder / "File1" / "img").mkdir(parents=True)
        meta = {"classes": [{"title": c, "shape": "polygon"} for c in classes]}
        (folder / "meta.json").write_text(json.dumps(meta))

    triangle = [[10, 10], [200, 10], [10, 150]]
    for i in range(n_images):
        name = f"Car damages {i}.png"
        for folder in (damage, parts):
            Image.new("RGB", (800, 600), "gray").save(folder / "File1" / "img" / name)
        objects = [polygon("Scratch", triangle), polygon("Flaking", triangle)]
        if i == 0:
            objects.append(polygon("Scratch", [[1, 1], [2, 2]]))  # degenerate
            objects.append(
                {"classTitle": "Dent", "geometryType": "bitmap"}
            )  # not a polygon
        (damage / "File1" / "ann" / f"{name}.json").write_text(
            json.dumps({"objects": objects})
        )
        part_objects = {"objects": [polygon("Hood", triangle)]}
        (parts / "File1" / "ann" / f"{name}.json").write_text(json.dumps(part_objects))

    # One image too small for training.
    small = "Car damages small.png"
    Image.new("RGB", (200, 150), "gray").save(damage / "File1" / "img" / small)
    (damage / "File1" / "ann" / f"{small}.json").write_text(json.dumps({"objects": []}))


def test_end_to_end(tmp_path):
    data_dir, out_dir = tmp_path / "hitl", tmp_path / "yolo"
    build_fake_export(data_dir)

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--data-dir",
            str(data_dir),
            "--out-dir",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert (
        "Car parts dataset" in result.stdout
    )  # found the damage folder by its classes
    assert "short side < min-side: 1" in result.stdout
    assert "degenerate polygons: 1" in result.stdout
    assert "non-polygon objects: 1" in result.stdout

    data = yaml.safe_load((out_dir / "data.yaml").read_text())
    names = list(data["names"].values())
    assert names[:2] == ["scratch", "paint_damage"]

    with open(out_dir / "split_manifest.csv") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 20
    assert {r["split"] for r in rows} == {"train", "val", "test"}
    assert all(r["image"].startswith("hitl_") and " " not in r["image"] for r in rows)

    row = rows[0]
    label = (
        out_dir / "labels" / row["split"] / (Path(row["image"]).stem + ".txt")
    ).read_text()
    class_ids = sorted(int(line.split()[0]) for line in label.splitlines())
    assert class_ids == [names.index("scratch"), names.index("paint_damage")]

"""Runs prepare_vehide.py on a tiny fake dataset shaped like VehiDE."""

import csv
import json
import subprocess
import sys
from pathlib import Path

import yaml
from PIL import Image

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare_vehide.py"

TRIANGLE = {"all_x": [10, 200, 10], "all_y": [10, 10, 150], "class": "tray_son"}


def make_image(path: Path, size: tuple[int, int], orientation: int = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", size, "gray")
    exif = img.getexif()
    if orientation != 1:
        exif[274] = orientation
    img.save(path, exif=exif)


def build_fake_vehide(root: Path) -> None:
    train, val = {}, {}
    # 40 groups of 2 photos each, split across VehiDE's train and val like the real data.
    for g in range(40):
        prefix = f"0101{2020 + g % 3}_{100000 + g}"
        for i, (ann, folder) in enumerate(
            [(train, "image/image"), (val, "validation/validation")]
        ):
            name = f"{prefix}image{i}.jpg"
            make_image(root / folder / name, (800, 600))
            ann[name] = {"name": name, "regions": [TRIANGLE]}
    # One tiny image and one EXIF-rotated image: both must be dropped.
    make_image(root / "image/image/02022020_000001image1.jpg", (204, 153))
    train["02022020_000001image1.jpg"] = {
        "name": "02022020_000001image1.jpg",
        "regions": [TRIANGLE],
    }
    make_image(
        root / "image/image/02022020_000002image1.jpg", (800, 600), orientation=6
    )
    train["02022020_000002image1.jpg"] = {
        "name": "02022020_000002image1.jpg",
        "regions": [TRIANGLE],
    }
    # A truncated JPEG, like the ones Ultralytics found in VehiDE: must be dropped.
    broken = root / "image/image/02022020_000003image1.jpg"
    make_image(broken, (800, 600))
    broken.write_bytes(broken.read_bytes()[:-200])
    train["02022020_000003image1.jpg"] = {
        "name": "02022020_000003image1.jpg",
        "regions": [TRIANGLE],
    }
    (root / "0Train_via_annos.json").write_text(json.dumps(train))
    (root / "0Val_via_annos.json").write_text(json.dumps(val))


def test_end_to_end(tmp_path):
    data_dir, out_dir = tmp_path / "vehide", tmp_path / "yolo"
    build_fake_vehide(data_dir)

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
    assert "short side < min-side: 1" in result.stdout
    assert "EXIF rotation tag: 1" in result.stdout
    assert "corrupt image file: 1" in result.stdout

    data = yaml.safe_load((out_dir / "data.yaml").read_text())
    assert data["names"][0] == "scratch"

    with open(out_dir / "split_manifest.csv") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 80  # 83 images minus the 3 dropped
    splits_per_group: dict[str, set[str]] = {}
    for row in rows:
        splits_per_group.setdefault(row["group"], set()).add(row["split"])
    assert all(len(s) == 1 for s in splits_per_group.values())
    assert {r["split"] for r in rows} == {"train", "val", "test"}

    row = rows[0]
    label = (
        out_dir / "labels" / row["split"] / (Path(row["image"]).stem + ".txt")
    ).read_text()
    assert label.strip() == "0 0.012500 0.016667 0.250000 0.016667 0.012500 0.250000"
    assert (out_dir / "images" / row["split"] / row["image"]).is_symlink()

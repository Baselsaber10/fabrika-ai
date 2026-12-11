import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from merge_yolo import choose_duplicates, dhash, remap_label  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "merge_yolo.py"


def noisy_image(seed: int, size=(320, 240)) -> Image.Image:
    rng = np.random.default_rng(seed)
    return Image.fromarray(rng.integers(0, 255, (size[1], size[0], 3), dtype=np.uint8))


def test_dhash_survives_resizing_but_separates_different_images(tmp_path):
    a, a_small, b = tmp_path / "a.png", tmp_path / "a_small.png", tmp_path / "b.png"
    img = (
        noisy_image(1).resize((32, 24)).resize((320, 240))
    )  # smooth enough to resize stably
    img.save(a)
    img.resize((160, 120)).save(a_small)
    noisy_image(2).resize((32, 24)).resize((320, 240)).save(b)
    assert dhash(a) == dhash(a_small)
    assert dhash(a) != dhash(b)


def test_remap_label_rewrites_class_ids_by_name():
    text = "0 0.1 0.1 0.2 0.1 0.1 0.2\n1 0.3 0.3 0.4 0.3 0.3 0.4\n"
    old = {0: "dent", 1: "scratch"}
    new = {"scratch": 0, "paint_damage": 1, "dent": 2}
    out = remap_label(text, old, new).splitlines()
    assert [line.split()[0] for line in out] == ["2", "0"]
    assert out[0].split()[1:] == text.splitlines()[0].split()[1:]


def test_duplicate_in_train_and_test_keeps_the_test_copy():
    items = [
        {"hash": 7, "split": "train", "source": "a"},
        {"hash": 7, "split": "test", "source": "b"},
        {"hash": 9, "split": "train", "source": "a"},
    ]
    dropped = choose_duplicates(items)
    assert dropped == [items[0]]


def make_dataset(root: Path, names: dict, images: dict) -> Path:
    """images: {split: [(file name, PIL image, label text)]}"""
    for split, entries in images.items():
        (root / "images" / split).mkdir(parents=True, exist_ok=True)
        (root / "labels" / split).mkdir(parents=True, exist_ok=True)
        for name, img, label in entries:
            img.save(root / "images" / split / name)
            (root / "labels" / split / (Path(name).stem + ".txt")).write_text(label)
    data = {"path": str(root), "names": names}
    (root / "data.yaml").write_text(yaml.safe_dump(data))
    return root / "data.yaml"


def test_end_to_end_merge(tmp_path):
    shared = noisy_image(5).resize((32, 24)).resize((320, 240))
    a_yaml = make_dataset(
        tmp_path / "a",
        {0: "scratch", 1: "dent"},
        {
            "train": [
                ("a1.png", noisy_image(10), "1 0.1 0.1 0.3 0.1 0.1 0.3\n"),
                (
                    "a2.png",
                    shared,
                    "0 0.1 0.1 0.3 0.1 0.1 0.3\n",
                ),  # duplicate of b's test image
            ],
            "test": [("a3.png", noisy_image(11), "0 0.1 0.1 0.3 0.1 0.1 0.3\n")],
        },
    )
    b_yaml = make_dataset(
        tmp_path / "b",
        {0: "corrosion", 1: "paint_damage"},
        {
            "train": [("b1.png", noisy_image(12), "1 0.1 0.1 0.3 0.1 0.1 0.3\n")],
            "test": [("b2.png", shared, "0 0.1 0.1 0.3 0.1 0.1 0.3\n")],
        },
    )
    out = tmp_path / "merged"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--datasets",
            f"a={a_yaml}",
            f"b={b_yaml}",
            "--out-dir",
            str(out),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "Duplicates dropped: 1" in result.stdout
    assert "a/train/a2.png -> b/test/b2.png" in result.stdout
    dup = (out / "duplicates.csv").read_text().splitlines()[1].split(",")
    assert dup[:2] == ["a/train/a2.png", "b/test/b2.png"]
    assert Path(dup[2]).exists() and Path(dup[3]).exists()

    data = yaml.safe_load((out / "data.yaml").read_text())
    assert list(data["names"].values()) == [
        "scratch",
        "paint_damage",
        "dent",
        "corrosion",
    ]
    assert not (out / "images" / "train" / "a2.png").exists()  # training copy dropped
    assert (out / "images" / "test" / "b2.png").exists()

    a1 = (out / "labels" / "train" / "a1.txt").read_text().split()[0]
    b1 = (out / "labels" / "train" / "b1.txt").read_text().split()[0]
    assert data["names"][int(a1)] == "dent"
    assert data["names"][int(b1)] == "paint_damage"

    b_eval = yaml.safe_load((out / "data_b.yaml").read_text())
    assert (out / b_eval["test"]).read_text().split() == [
        str(out / "images" / "test" / "b2.png")
    ]

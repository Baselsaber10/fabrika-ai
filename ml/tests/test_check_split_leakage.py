import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_split_leakage import leaked  # noqa: E402


def test_counts_eval_images_with_a_training_sibling_seconds_away():
    rows = [
        {"image": "13012020_112755image1.jpg", "split": "train"},
        {"image": "13012020_112801image2.jpg", "split": "val"},  # 6 s later: leak
        {"image": "13012020_150000image3.jpg", "split": "val"},  # hours later: fine
        {"image": "13012020_160000image4.jpg", "split": "test"},
        {"image": "13012020_160030image5.jpg", "split": "test"},  # sibling is test
    ]
    assert leaked(rows, 120) == {"val": (1, 2), "test": (0, 2)}

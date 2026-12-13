"""Download the licensed 3D car for a deploy and unpack it into public/car.

The model may be used in the app but not redistributed, so it is kept in the
private model repo rather than in git. Needs HF_TOKEN with read access to it.
Fails if the zip's SHA-256 differs from the one below, so only the reviewed
files ship, and refuses any entry that is not a plain file name.
"""

from __future__ import annotations

import hashlib
import os
import sys
import zipfile
from pathlib import Path

from huggingface_hub import hf_hub_download

WEB_DIR = Path(__file__).resolve().parents[1]
REPO = os.getenv("MODEL_REPO", "baselsaber01/fabrika-damage-v1")
FILE = "car-assets.zip"
SHA256 = "9d436a6335420755f9dc429909c18cef74e73c9f05bffe90bb63d362fe90d386"
ALLOWED = {".json", ".jpg", ".png"}


def main() -> int:
    path = Path(
        hf_hub_download(
            REPO, FILE, token=os.environ["HF_TOKEN"], local_dir="/tmp/car-download"
        )
    )
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SHA256:
        print(f"{FILE} has SHA-256 {digest}, expected {SHA256}")
        return 1
    out = WEB_DIR / "public" / "car"
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            name = info.filename
            if (
                "/" in name
                or "\\" in name
                or name.startswith(".")
                or Path(name).suffix not in ALLOWED
            ):
                print(f"refusing zip entry {name!r}")
                return 1
            (out / name).write_bytes(z.read(info))
    print(f"Unpacked {len(z.infolist())} files into {out}, checksum OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

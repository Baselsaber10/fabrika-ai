"""Upload the API to its Hugging Face Space. Run by CI after the tests pass.

Needs HF_TOKEN (write access to the Space only) and HF_SPACE_ID (owner/name).
Without a token it does nothing, so forks and Dependabot runs pass.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from huggingface_hub import CommitOperationAdd, HfApi

API_DIR = Path(__file__).resolve().parents[1]
FILES = ["Dockerfile", ".dockerignore", "pyproject.toml", "requirements.lock"]
FOLDERS = ["app", "core", "config"]


def main() -> None:
    token, space = os.getenv("HF_TOKEN"), os.getenv("HF_SPACE_ID")
    if not token or not space:
        print("HF_TOKEN or HF_SPACE_ID not set: skipping deploy")
        return
    paths = [API_DIR / f for f in FILES]
    for folder in FOLDERS:
        paths += [
            p
            for p in (API_DIR / folder).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        ]
    ops = [CommitOperationAdd(str(p.relative_to(API_DIR)), str(p)) for p in paths]
    ops.append(
        CommitOperationAdd("README.md", str(API_DIR / "deploy" / "space_README.md"))
    )

    api = HfApi(token=token)
    existing = set(api.list_repo_files(space, repo_type="space"))
    wanted = {op.path_in_repo for op in ops} | {".gitattributes"}
    stale = sorted(existing - wanted)
    if stale:
        api.delete_files(
            space,
            delete_patterns=stale,
            repo_type="space",
            commit_message="Remove files no longer deployed",
        )
    sha = os.getenv("GITHUB_SHA", "local")[:7]
    info = api.create_commit(
        space, ops, repo_type="space", commit_message=f"Deploy {sha} from GitHub"
    )
    print(f"Deployed {len(ops)} files to {space}: {info.commit_url}")


if __name__ == "__main__":
    sys.exit(main())

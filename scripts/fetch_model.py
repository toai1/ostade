#!/usr/bin/env python3
"""Download the local GGUF model used by Ostade (the legal assistant).

The model is optional: installers built without it still work, but Ostade then
answers only from the built-in law base or a member's own provider. Release
builds should include it so the assistant works offline out of the box.

    python scripts/fetch_model.py                 # ~2.4 GB download
    python scripts/fetch_model.py --check         # show URL and expected size
    python scripts/fetch_model.py --source D:\\model.gguf   # offline copy
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DEST = ROOT / "llm-model-dist" / "models" / "qwen3-4b-instruct-2507-q4_k_m.gguf"
DEFAULT_URL = (
    "https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/main/"
    "Qwen3-4B-Instruct-2507-Q4_K_M.gguf?download=true"
)
EXPECTED_BYTES = 2_497_281_120  # Q4_K_M, 4.0B parameters


def human(size: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def remote_size(url: str) -> int | None:
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "ostade-build"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            value = response.headers.get("Content-Length")
            return int(value) if value else None
    except Exception:
        return None


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "ostade-build"})
    with urllib.request.urlopen(request, timeout=120) as response:
        total = int(response.headers.get("Content-Length") or 0)
        downloaded = 0
        with partial.open("wb") as handle:
            while True:
                chunk = response.read(4 * 1024 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
                downloaded += len(chunk)
                if total:
                    percent = downloaded * 100 // total
                    print(f"\r  downloading {percent:3d}% ({human(downloaded)} / {human(total)})", end="")
                else:
                    print(f"\r  downloading {human(downloaded)}", end="")
    print()
    partial.replace(destination)


def copy_source(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.resolve() == destination.resolve():
        return
    print(f"Copying {source} -> {destination}")
    shutil.copy2(source, destination)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dest", type=Path, default=DEFAULT_DEST)
    parser.add_argument("--url", default=os.environ.get("OSTADE_MODEL_URL") or os.environ.get("MIZAN_MODEL_URL", DEFAULT_URL))
    parser.add_argument("--source", type=Path, help="copy an already downloaded GGUF instead of downloading")
    parser.add_argument("--sha256", help="expected SHA-256 checksum (optional)")
    parser.add_argument("--check", action="store_true", help="only print the resolved URL")
    parser.add_argument("--force", action="store_true", help="replace an existing model")
    args = parser.parse_args(argv)

    destination = args.dest.expanduser().resolve()

    if destination.is_file() and not args.force:
        size = destination.stat().st_size
        print(f"Model already present: {destination} ({human(size)})")
        if args.sha256:
            actual = sha256(destination)
            if actual.lower() != args.sha256.lower():
                raise SystemExit(f"Checksum mismatch: {actual}")
        return 0

    if args.source:
        source = args.source.expanduser().resolve()
        if not source.is_file():
            raise SystemExit(f"Source model not found: {source}")
        copy_source(source, destination)
    else:
        size = remote_size(args.url)
        print(f"Model URL: {args.url}")
        print(f"Expected size: {human(size) if size else human(EXPECTED_BYTES)}")
        print(f"Destination: {destination}")
        if args.check:
            return 0
        download(args.url, destination)

    if args.sha256:
        actual = sha256(destination)
        if actual.lower() != args.sha256.lower():
            destination.unlink(missing_ok=True)
            raise SystemExit(f"Checksum mismatch: got {actual}, expected {args.sha256}")

    print(f"Model ready: {destination} ({human(destination.stat().st_size)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

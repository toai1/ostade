"""Create the clean source archive shipped alongside the installers.

The archive must contain everything needed to build Ostade from source while
staying free of third-party dependencies, build outputs, local databases,
downloaded models, caches and secrets.

Usage:
    python scripts/make_source_zip.py [--output build/Ostade-1.1.0-source.zip]
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import os
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DEFAULT_OUTPUT = ROOT / "build" / "Ostade-1.1.0-source.zip"
ARCHIVE_PREFIX = "ostade-source"

# Directory names that never belong in a source release. Matched at any depth.
EXCLUDED_DIR_NAMES = {
    ".cache",
    ".freebuff",
    ".git",
    ".idea",
    ".mypy_cache",
    ".next",
    ".pytest_cache",
    ".ruff_cache",
    ".turbo",
    ".venv",
    "__pycache__",
    "env",
    "node_modules",
    "venv",
}

# Paths relative to the repository root that are generated or machine-local.
EXCLUDED_DIR_PATHS = {
    "build",
    "data",
    "frontend/out",
    "frontend-out",
    "frontend/www",
    "backend/data",
    "backend/dist",
    "backend/build",
    "backend/processed",
    "backend/uploads",
    "backend-dist",
    "electron/dist",
    "installer/Output",
    "llm-model-dist",
    "llm-runtime-dist",
    "whisper-dist",
}

# File name patterns that are generated, downloaded, secret or scratch data.
EXCLUDED_FILE_PATTERNS = {
    ".DS_Store",
    "Thumbs.db",
    "*.aab",
    "*.apk",
    "*.AppImage",
    "*.db",
    "*.db-shm",
    "*.db-wal",
    "*.deb",
    "*.dll",
    "*.dmg",
    "*.exe",
    "*.gguf",
    "*.ipa",
    "*.key",
    "*.log",
    "*.msi",
    "*.onnx",
    "*.p12",
    "*.pem",
    "*.pfx",
    "*.pt",
    "*.pth",
    "*.pyc",
    "*.pyo",
    "*.rpm",
    "*.safetensors",
    "*.sqlite",
    "*.sqlite3",
    "*.zip",
    "tmp-*",
    "tmp_*",
}

# Environment files are only useful as templates; anything else may hold keys.
EXCLUDED_ENV_FILES = {
    ".env",
    "env.production",
}

# Scratch artefacts left over from manual testing at the repository root.
EXCLUDED_ROOT_FILES = {
    "test_exe_ocr.png",
    "test_ocr.png",
    "test_ocr2.png",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_excluded(rel: Path) -> bool:
    parts = rel.parts
    if any(part in EXCLUDED_DIR_NAMES for part in parts[:-1]):
        return True

    posix = rel.as_posix()
    for dir_path in EXCLUDED_DIR_PATHS:
        if posix == dir_path or posix.startswith(dir_path + "/"):
            return True

    name = rel.name
    if name in EXCLUDED_ENV_FILES:
        return True
    if name.startswith(".env.") and name != ".env.example":
        return True
    if len(parts) == 1 and name in EXCLUDED_ROOT_FILES:
        return True
    return any(fnmatch.fnmatch(name, pattern) for pattern in EXCLUDED_FILE_PATTERNS)


def collect_files() -> tuple[list[Path], int]:
    files: list[Path] = []
    skipped = 0
    for current, dirnames, filenames in os.walk(ROOT):
        current_path = Path(current)
        rel_dir = current_path.relative_to(ROOT)

        kept_dirs = []
        for dirname in sorted(dirnames):
            rel_child = rel_dir / dirname if rel_dir.parts else Path(dirname)
            if (
                dirname in EXCLUDED_DIR_NAMES
                or rel_child.as_posix() in EXCLUDED_DIR_PATHS
            ):
                skipped += 1
                continue
            kept_dirs.append(dirname)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            rel_file = rel_dir / filename if rel_dir.parts else Path(filename)
            if is_excluded(rel_file):
                skipped += 1
                continue
            if rel_file == DEFAULT_OUTPUT.relative_to(ROOT):
                skipped += 1
                continue
            files.append(rel_file)

    return sorted(files), skipped


def build_archive(output: Path) -> tuple[int, str]:
    files, skipped = collect_files()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    with zipfile.ZipFile(
        output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for rel in files:
            archive.write(ROOT / rel, f"{ARCHIVE_PREFIX}/{rel.as_posix()}")

    size_mb = output.stat().st_size / (1024 * 1024)
    print(f"Archive : {output}")
    print(f"Files   : {len(files)}")
    print(f"Skipped : {skipped} paths")
    print(f"Size    : {size_mb:.2f} MB")
    print(f"SHA-256 : {sha256(output)}")
    return len(files), sha256(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    started = time.time()
    build_archive(args.output.resolve())
    print(f"Elapsed : {time.time() - started:.1f}s")


if __name__ == "__main__":
    main()

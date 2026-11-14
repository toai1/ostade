#!/usr/bin/env python3
"""Build the optional offline speech engine (whisper.cpp + base model).

whisper.cpp does not publish ready-made binaries, so this script compiles it on
the machine that will run Ostade. Speech is an optional feature: when
``whisper-dist/`` is missing the app simply hides / disables transcription and
everything else keeps working.

Requirements: git, CMake 3.20+, and a C/C++ toolchain (Visual Studio Build
Tools on Windows, Xcode command line tools on macOS, build-essential on Linux).

    python scripts/fetch_whisper.py                 # build + download model
    python scripts/fetch_whisper.py --shell-only    # downloads model only
    python scripts/fetch_whisper.py --from-dir D:\\whisper-build
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DEST = ROOT / "whisper-dist"
MODEL_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin"
REPO = "https://github.com/ggml-org/whisper.cpp.git"


def run(command: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(str(part) for part in command))
    subprocess.run([str(part) for part in command], cwd=cwd, check=True)


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "ostade-build"})
    with urllib.request.urlopen(request, timeout=120) as response:
        total = int(response.headers.get("Content-Length") or 0)
        downloaded = 0
        with partial.open("wb") as handle:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
                downloaded += len(chunk)
                if total:
                    percent = downloaded * 100 // total
                    print(f"\r  downloading {percent:3d}%", end="")
    print()
    partial.replace(destination)


def find_binary(root: Path) -> Path | None:
    names = {"whisper-cli", "whisper-cli.exe", "main", "main.exe"}
    candidates = [p for p in root.rglob("*") if p.is_file() and p.name in names]
    if not candidates:
        return None
    # Prefer the Release output when a multi-config generator was used.
    candidates.sort(key=lambda p: ("release" not in str(p).lower(), len(str(p))))
    return candidates[0]


def runtime_files(binary: Path) -> list[Path]:
    parent = binary.parent
    files = []
    for candidate in parent.iterdir():
        if not candidate.is_file():
            continue
        if candidate == binary:
            files.append(candidate)
        elif candidate.suffix.lower() in (".dll", ".dylib", ".so") or ".so." in candidate.name:
            files.append(candidate)
    return files


def copy_runtime(binary: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for candidate in runtime_files(binary):
        shutil.copy2(candidate, destination / candidate.name)
        if os.name != "nt":
            try:
                mode = (destination / candidate.name).stat().st_mode
                (destination / candidate.name).chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            except OSError:
                pass


def build_from_source(destination: Path) -> None:
    if shutil.which("git") is None:
        raise SystemExit("git is required to build whisper.cpp.")
    if shutil.which("cmake") is None:
        raise SystemExit("CMake is required to build whisper.cpp (https://cmake.org/download/).")
    with tempfile.TemporaryDirectory(prefix="ostade-whisper-") as temporary:
        source = Path(temporary) / "whisper.cpp"
        run(["git", "clone", "--depth", "1", REPO, source])
        build = source / "build"
        run(
            [
                "cmake",
                "-S",
                source,
                "-B",
                build,
                "-DCMAKE_BUILD_TYPE=Release",
                "-DWHISPER_BUILD_TESTS=OFF",
                "-DWHISPER_BUILD_SERVER=OFF",
                "-DWHISPER_BUILD_EXAMPLES=ON",
            ]
        )
        run(["cmake", "--build", build, "--config", "Release", "--parallel"])
        binary = find_binary(build)
        if binary is None:
            raise SystemExit("whisper.cpp build finished but no CLI binary was found.")
        copy_runtime(binary, destination)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dest", type=Path, default=DEFAULT_DEST)
    parser.add_argument("--from-dir", type=Path, help="copy an existing whisper.cpp build instead of compiling")
    parser.add_argument("--no-model", action="store_true", help="skip downloading ggml-base.bin")
    parser.add_argument("--shell-only", action="store_true", help="only download the model")
    parser.add_argument("--force", action="store_true", help="rebuild / replace existing files")
    args = parser.parse_args(argv)

    destination = args.dest.expanduser().resolve()
    binary_names = ("whisper-cli.exe", "whisper-cli", "main.exe", "main")

    if args.shell_only:
        pass
    elif args.from_dir:
        source = args.from_dir.expanduser().resolve()
        if not source.is_dir():
            raise SystemExit(f"Build folder not found: {source}")
        binary = next((source / name for name in binary_names if (source / name).is_file()), None)
        if binary is None:
            binary = find_binary(source)
        if binary is None:
            raise SystemExit("No whisper CLI binary in the supplied folder.")
        copy_runtime(binary, destination)
        print(f"whisper.cpp runtime copied to {destination}")
    elif args.force or not any((destination / name).is_file() for name in binary_names):
        build_from_source(destination)
        print(f"whisper.cpp built in {destination}")
    else:
        print(f"whisper.cpp already present in {destination} (use --force to rebuild).")

    model = destination / "ggml-base.bin"
    if not args.no_model:
        if model.is_file() and not args.force:
            print(f"Speech model already present: {model}")
        else:
            print(f"Downloading speech model: {MODEL_URL}")
            download(MODEL_URL, model)

    if platform.system() == "Darwin":
        try:
            subprocess.run(["xattr", "-cr", str(destination)], check=False)
            for candidate in destination.iterdir():
                if candidate.is_file() and candidate.suffix in ("", ".dylib"):
                    subprocess.run(
                        ["codesign", "--force", "--sign", "-", str(candidate)],
                        check=False,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
        except OSError:
            pass

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Download the llama.cpp CPU runtime for the current (or requested) platform.

llama.cpp publishes no "stable" binaries, but every nightly release (tags such
as ``b12110``) ships prebuilt archives for Windows, macOS and Linux on x64 and
arm64.  This script downloads the matching archive, extracts it, flattens the
result into ``llm-runtime-dist/`` and (on macOS) ad-hoc signs the binaries so
Gatekeeper accepts them inside the hardened-runtime app.

Examples::

    python scripts/fetch_llama.py                      # host platform/arch
    python scripts/fetch_llama.py --arch arm64         # Raspberry Pi / ARM Mac
    python scripts/fetch_llama.py --platform linux --arch arm64
    python scripts/fetch_llama.py --latest             # newest nightly tag
    python scripts/fetch_llama.py --archive llama.zip  # offline install
"""

from __future__ import annotations

import argparse
import os
import platform as host_platform
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

GITHUB_API = "https://api.github.com/repos/ggml-org/llama.cpp/releases"
DEFAULT_TAG = os.environ.get("LLAMA_TAG", "b12110")
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DEST = ROOT / "llm-runtime-dist"

PLATFORM_KEYS = {
    "win": "win",
    "win32": "win",
    "windows": "win",
    "mac": "macos",
    "macos": "macos",
    "darwin": "macos",
    "linux": "ubuntu",
    "ubuntu": "ubuntu",
}

# Accelerator builds that need a GPU driver / SDK we do not ship. The app uses
# the plain CPU build so it runs on every machine.
UNSUPPORTED_MARKERS = ("cuda", "cudart", "vulkan", "hip", "rocm", "sycl", "kompute", "opencl", "musa")


def normalize_platform(value: str | None = None) -> str:
    if value:
        key = value.strip().lower()
    else:
        key = sys.platform
    if key not in PLATFORM_KEYS:
        raise SystemExit(f"Unsupported platform: {value or sys.platform!r}")
    return PLATFORM_KEYS[key]


def normalize_arch(value: str | None = None) -> str:
    key = (value or host_platform.machine()).strip().lower()
    aliases = {
        "x86_64": "x64",
        "amd64": "x64",
        "x64": "x64",
        "aarch64": "arm64",
        "arm64": "arm64",
    }
    if key not in aliases:
        raise SystemExit(f"Unsupported architecture: {value or host_platform.machine()!r}")
    return aliases[key]


def asset_suffixes(platform_key: str) -> tuple[str, ...]:
    return (".zip",) if platform_key == "win" else (".tar.gz", ".tgz")


def choose_asset(names: list[str], platform_key: str, arch: str) -> str:
    """Pick the CPU runtime asset for ``platform_key``/``arch`` from a release."""
    suffixes = asset_suffixes(platform_key)
    arch_tokens = ("x64", "amd64", "x86_64") if arch == "x64" else ("arm64", "aarch64")
    matches: list[str] = []
    for name in names:
        lower = name.lower()
        if not lower.startswith("llama-") or not lower.endswith(suffixes):
            continue
        if any(marker in lower for marker in UNSUPPORTED_MARKERS):
            continue
        if platform_key not in lower:
            continue
        if not any(f"-{token}." in lower or f"-{token}-" in lower for token in arch_tokens):
            continue
        matches.append(name)
    if not matches:
        raise SystemExit(
            f"No llama.cpp asset found for {platform_key}/{arch}. "
            "Pass --tag <nightly> or download an archive manually and use --archive."
        )
    # Prefer the smallest/most specific name (plain CPU build) and stable order.
    matches.sort(key=lambda n: (("cpu" not in n.lower()), len(n)))
    return matches[0]


def github_json(url: str) -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ostade-build",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        import json

        return json.load(response)


def resolve_release(tag: str | None, use_latest: bool) -> tuple[str, str]:
    """Return ``(tag, archive_url)`` for the release to install."""
    if use_latest:
        releases = github_json(f"{GITHUB_API}?per_page=40")
        for release in releases:
            candidate = release.get("tag_name", "")
            if re.fullmatch(r"b\d+", candidate):
                tag = candidate
                assets = release.get("assets", [])
                break
        else:
            raise SystemExit("Could not find a recent llama.cpp nightly release.")
    else:
        tag = tag or DEFAULT_TAG
        release = github_json(f"{GITHUB_API}/tags/{tag}")
        assets = release.get("assets", [])
    return tag, assets


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "ostade-build"})
    with urllib.request.urlopen(request, timeout=120) as response:
        total = int(response.headers.get("Content-Length") or 0)
        downloaded = 0
        with destination.open("wb") as handle:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
                downloaded += len(chunk)
                if total:
                    percent = downloaded * 100 // total
                    print(f"\r  downloading {percent:3d}% ({downloaded / 1e6:.1f} MB)", end="")
                else:
                    print(f"\r  downloading {downloaded / 1e6:.1f} MB", end="")
    print()


def extract(archive: Path, destination: Path) -> None:
    if archive.name.lower().endswith(".zip"):
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(destination)
    else:
        with tarfile.open(archive, "r:*") as bundle:
            bundle.extractall(destination)


def find_server(root: Path) -> Path | None:
    names = {"llama-server", "llama-server.exe"}
    for candidate in root.rglob("*"):
        if candidate.is_file() and candidate.name in names:
            return candidate
    return None


def install_tree(source: Path, destination: Path) -> None:
    """Copy everything that sits next to ``llama-server`` into ``destination``."""
    destination.mkdir(parents=True, exist_ok=True)
    for entry in source.iterdir():
        target = destination / entry.name
        if entry.is_dir():
            shutil.copytree(entry, target, dirs_exist_ok=True)
        else:
            shutil.copy2(entry, target)


def make_executable(directory: Path) -> None:
    for candidate in directory.iterdir():
        if not candidate.is_file():
            continue
        try:
            mode = candidate.stat().st_mode
            candidate.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        except OSError:
            pass


def ad_hoc_sign(directory: Path, platform_key: str) -> None:
    if platform_key != "macos":
        return
    # Unsigned binaries downloaded from the internet are quarantined/killed by
    # Gatekeeper. An ad-hoc signature is enough for local, non-notarized builds.
    try:
        subprocess.run(["xattr", "-cr", str(directory)], check=False)
    except OSError:
        pass
    for candidate in directory.iterdir():
        if not candidate.is_file():
            continue
        if candidate.suffix.lower() not in (".dylib", "") and candidate.name != "llama-server":
            continue
        try:
            subprocess.run(
                ["codesign", "--force", "--sign", "-", str(candidate)],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            pass


def install_from_archive(
    archive: Path,
    destination: Path,
    platform_key: str,
    force: bool,
) -> Path:
    if destination.exists() and force:
        shutil.rmtree(destination)
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ostade-llama-") as temporary:
        staging = Path(temporary)
        print(f"Extracting {archive.name} ...")
        extract(archive, staging)
        server = find_server(staging)
        if server is None:
            raise SystemExit("The archive does not contain llama-server.")
        install_tree(server.parent, destination)
    make_executable(destination)
    ad_hoc_sign(destination, platform_key)
    return destination


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--platform", help="win, macos or linux (default: this machine)")
    parser.add_argument("--arch", help="x64 or arm64 (default: this machine)")
    parser.add_argument("--tag", default=None, help=f"llama.cpp nightly tag (default: {DEFAULT_TAG})")
    parser.add_argument("--latest", action="store_true", help="use the newest nightly tag")
    parser.add_argument("--dest", type=Path, default=DEFAULT_DEST, help="output folder")
    parser.add_argument("--archive", type=Path, help="install from an already downloaded archive")
    parser.add_argument("--force", action="store_true", help="replace an existing runtime")
    parser.add_argument("--check", action="store_true", help="print the resolved asset without downloading")
    args = parser.parse_args(argv)

    platform_key = normalize_platform(args.platform)
    arch = normalize_arch(args.arch)

    if args.archive:
        archive = args.archive.expanduser().resolve()
        if not archive.is_file():
            raise SystemExit(f"Archive not found: {archive}")
        destination = install_from_archive(archive, args.dest.resolve(), platform_key, args.force)
        print(f"llama.cpp runtime installed in {destination}")
        return 0

    tag, assets = resolve_release(args.tag, args.latest)
    names = [asset.get("name", "") for asset in assets]
    asset_name = choose_asset(names, platform_key, arch)
    asset = next(a for a in assets if a.get("name") == asset_name)
    url = asset.get("browser_download_url")
    print(f"llama.cpp {tag} -> {asset_name}")
    if args.check:
        print(url)
        return 0

    if (args.dest / ("llama-server.exe" if platform_key == "win" else "llama-server")).exists() and not args.force:
        print(f"Runtime already present in {args.dest} (use --force to replace).")
        return 0

    with tempfile.TemporaryDirectory(prefix="ostade-llama-") as temporary:
        archive = Path(temporary) / asset_name
        print(f"Downloading {url}")
        download(url, archive)
        destination = install_from_archive(archive, args.dest.resolve(), platform_key, args.force)
    print(f"llama.cpp runtime installed in {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

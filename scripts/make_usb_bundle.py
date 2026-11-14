#!/usr/bin/env python3
"""Assemble the clean, all-platform USB bundle for Ostade.

The bundle contains:

  START-HERE.txt                     quick start and layout
  manual/                            PowerPoint, PDF and HTML user manual
  source/                            clean source tree (from the source ZIP)
  installers/windows/                full Inno setup + lite NSIS installer
  installers/macos/README.txt        native build instructions
  installers/linux/README.txt        native build instructions
  SHA256SUMS.txt                     checksums for every file

Usage:
    python scripts/make_usb_bundle.py --drive D:
    python scripts/make_usb_bundle.py --drive D: --force

The portable ZIP is intentionally not copied by default: it duplicates the
model already inside the full installer and does not fit on small drives.
Pass --with-portable to include it when the drive has room.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = "1.1.0"

SOURCE_ZIP = ROOT / "build" / f"Ostade-{VERSION}-source.zip"
FULL_SETUP = ROOT / "installer" / "Output" / f"Ostade-Setup-{VERSION}.exe"
LITE_SETUP = ROOT / "build" / "electron-dist" / f"Ostade-{VERSION}-win-x64-NO-AI-MODEL.exe"
PORTABLE_ZIP = ROOT / "build" / "electron-dist" / f"Ostade-{VERSION}-win-x64.zip"
MANUAL_DIR = ROOT / "manual"

START_HERE = """Ostade {version} - start here
================================

Ostade is a private practice platform for lawyers: matter-centric case
management, an Algerian-law AI assistant (Ostade) and a complete file
toolkit, in Arabic, French and English.

WHAT IS ON THIS USB
-------------------
  manual\\Ostade-User-Manual.pptx    visual user manual (open in PowerPoint)
  manual\\Ostade-User-Manual.pdf     the same manual for any PDF reader
  manual\\Ostade-User-Manual.html    the same manual in any browser (no internet)
  installers\\windows\\              ready-to-run Windows installers
  source\\                           clean source code for every platform
  SHA256SUMS.txt                    checksums for the files on this USB

INSTALL ON WINDOWS (recommended)
--------------------------------
1. Open  installers\\windows\\Ostade-Setup-{version}.exe
2. Follow Next -> Next -> Install. No administrator prompt is needed.
3. Start Ostade from the desktop shortcut.

The full setup includes the 2.5 GB local AI model. It installs per user in
%LOCALAPPDATA%\\Programs\\Ostade and keeps your data in %APPDATA%\\Ostade.

On a slow PC, leave the Ostade switch on "Fast" (the default): the app answers
from the law base and saved web sources in seconds and does not load the model.
Press "AI on" only when you want the deeper on-device answers.

LITE INSTALLER (small, no AI model)
-----------------------------------
  installers\\windows\\Ostade-{version}-win-x64-NO-AI-MODEL.exe

Use this if disk space is tight. Ostade still works with the law base, web
sources and any hosted AI provider you connect with your own key.

MACOS AND LINUX
---------------
There is no cross-compiled installer: the Python backend must be built on the
target system. The complete source and scripts are in source\\. See
  installers\\macos\\README.txt
  installers\\linux\\README.txt
  source\\docs\\BUILD_CROSS_PLATFORM.md

ANDROID
-------
A Capacitor Android project is included at source\\frontend\\android.

DEMO ACCOUNTS
-------------
  amina@mizan.demo      lawyer
  karim@mizan.demo      lawyer
  yasmine@mizan.demo    lawyer
  nadia@mizan.demo      guest
  omar@mizan.demo       guest
  Password for all: mizan12345

Change the passwords before entering real client data.

SECURITY
--------
Do not copy .env files, API keys or client databases back into the source
folder. The supplied source is clean and contains no secrets. Your practice
data lives outside the install folder, in %APPDATA%\\Ostade, and is not part of
this USB.

Version {version} - generated {date}.
"""


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_sources(with_portable: bool) -> list[Path]:
    required = [SOURCE_ZIP, FULL_SETUP, LITE_SETUP, MANUAL_DIR / "Ostade-User-Manual.pptx", MANUAL_DIR / "Ostade-User-Manual.html"]
    if with_portable:
        required.append(PORTABLE_ZIP)
    missing = [p for p in required if not p.exists()]
    if missing:
        print("Missing build artifacts:", file=sys.stderr)
        for path in missing:
            print(f"  - {path}", file=sys.stderr)
        raise SystemExit(1)
    return required


def extract_source(zip_path: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(destination)
    # The archive has a single top-level "ostade-source" folder.
    extracted = destination / "ostade-source"
    if extracted.is_dir():
        for item in extracted.iterdir():
            shutil.move(str(item), str(destination / item.name))
        extracted.rmdir()


def write_platform_readmes(target: Path) -> None:
    mac = target / "installers" / "macos"
    linux = target / "installers" / "linux"
    mac.mkdir(parents=True, exist_ok=True)
    linux.mkdir(parents=True, exist_ok=True)

    (mac / "README.txt").write_text(
        """Ostade {version} - macOS build
================================

No macOS installer is included on this USB because the Python backend cannot be
cross-compiled from Windows. Build it natively on a Mac; the source is in
source\\.

REQUIREMENTS
------------
  macOS 11 or newer (Intel or Apple Silicon)
  Xcode Command Line Tools:  xcode-select --install
  Python 3.11 or 3.12 (python.org build, not the 3.13 default)
  Node.js 18+ with npm
  Git (only needed for --with-whisper)

BUILD
-----
  cd source
  python3.11 -m venv .venv
  source .venv/bin/activate
  pip install -r backend/requirements.txt pyinstaller
  ./scripts/build_all.sh --with-model

Outputs land in  build/electron-dist/  as .dmg and .zip for the host CPU.
For the other architecture, run again with --arch arm64 or --arch x64 on that
machine (PyInstaller cannot cross-compile either).

SIGNING
-------
Unsigned builds open with Gatekeeper warnings. For distribution, sign with an
Apple Developer ID Application certificate and notarise with notarytool. Set
CSC_LINK / CSC_KEY_PASSWORD or let electron-builder read the login keychain.

The 2.5 GB model is optional. Without it Ostade uses the law base, saved web
sources and any provider you connect.

See source\\docs\\BUILD_CROSS_PLATFORM.md for the full matrix.
""".format(version=VERSION),
        encoding="utf-8",
    )
    (linux / "README.txt").write_text(
        """Ostade {version} - Linux build
===============================

No Linux installer is included on this USB because the Python backend cannot be
cross-compiled from Windows. Build it natively on Linux; the source is in
source\\.

REQUIREMENTS
------------
  A modern x86_64 or aarch64 distribution
  Python 3.11 or 3.12 (3.13 is not supported by the pinned wheels yet)
  Node.js 18+ with npm
  Build tools: gcc, make, patchelf, libfuse2 (for AppImage), dpkg (for .deb)

BUILD
-----
  cd source
  python3.11 -m venv .venv
  source .venv/bin/activate
  pip install -r backend/requirements.txt pyinstaller
  ./scripts/build_all.sh --with-model

Outputs land in  build/electron-dist/  as .AppImage and .deb for the host CPU.
Build arm64 on an arm64 machine (or a native arm64 container).

The 2.5 GB model is optional. Without it Ostade uses the law base, saved web
sources and any provider you connect.

See source\\docs\\BUILD_CROSS_PLATFORM.md for the full matrix.
""".format(version=VERSION),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble the Ostade USB bundle.")
    parser.add_argument("--drive", required=True, help="target drive, for example D:")
    parser.add_argument("--name", default=f"Ostade-{VERSION}", help="bundle folder name")
    parser.add_argument("--force", action="store_true", help="replace an existing bundle")
    parser.add_argument("--with-portable", action="store_true", help="also copy the portable ZIP")
    args = parser.parse_args()

    target = Path(args.drive.rstrip("\\/") + "\\") / args.name
    sources = check_sources(args.with_portable)
    total = sum(p.stat().st_size for p in sources)
    total += (SOURCE_ZIP.stat().st_size * 1.05)  # extracted source is a little larger
    free = shutil.disk_usage(target.anchor).free
    reclaimable = 0
    if target.exists() and args.force:
        reclaimable = sum(p.stat().st_size for p in target.rglob("*") if p.is_file())
    print(f"Target : {target}")
    print(f"Needed : {human(total)}")
    print(f"Free   : {human(free)}")
    if reclaimable:
        print(f"Reclaim: {human(reclaimable)} (existing bundle will be replaced)")
    if total > (free + reclaimable) * 0.98:
        raise SystemExit("Not enough free space on the target drive.")

    if target.exists():
        if not args.force:
            raise SystemExit(f"{target} already exists. Re-run with --force to replace it.")
        shutil.rmtree(target)
    target.mkdir(parents=True)

    # Manual
    manual_target = target / "manual"
    manual_target.mkdir()
    for item in MANUAL_DIR.glob("Ostade-User-Manual.*"):
        shutil.copy2(item, manual_target / item.name)

    # Windows installers
    win = target / "installers" / "windows"
    win.mkdir(parents=True)
    shutil.copy2(FULL_SETUP, win / FULL_SETUP.name)
    shutil.copy2(LITE_SETUP, win / LITE_SETUP.name)
    if args.with_portable:
        shutil.copy2(PORTABLE_ZIP, win / PORTABLE_ZIP.name)

    write_platform_readmes(target)

    # Clean source
    print("Extracting source ...")
    extract_source(SOURCE_ZIP, target / "source")

    # START-HERE
    start = START_HERE.format(version=VERSION, date=__import__("datetime").date.today().isoformat())
    (target / "START-HERE.txt").write_text(start, encoding="utf-8")

    # Checksums
    print("Writing checksums ...")
    lines = []
    for path in sorted(p for p in target.rglob("*") if p.is_file()):
        rel = path.relative_to(target).as_posix()
        lines.append(f"{sha256(path)}  {rel}")
    (target / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Bundle : {target}")
    print(f"Files  : {len(lines)}")
    print(f"Size   : {human(sum(p.stat().st_size for p in target.rglob('*') if p.is_file()))}")


if __name__ == "__main__":
    main()

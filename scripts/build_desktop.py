#!/usr/bin/env python3
"""One-command Ostade desktop build for Windows, macOS and Linux (x64 / arm64).

PyInstaller and electron-builder both produce *native* binaries: run this
script on the operating system and CPU architecture you want to ship (or use
the GitHub Actions matrix in ``.github/workflows/desktop.yml``).  The script
assembles everything the Electron shell expects:

    frontend-out/          static Next.js export
    backend-dist/          PyInstaller backend (one-folder, plus support files)
    llm-runtime-dist/      llama.cpp CPU runtime for this platform
    llm-model-dist/        optional Qwen GGUF model
    whisper-dist/          optional whisper.cpp speech engine
    build/electron-dist/   installers (NSIS / DMG / AppImage / DEB)

Examples::

    python scripts/build_desktop.py                     # host platform+arch
    python scripts/build_desktop.py --with-model        # include the GGUF model
    python scripts/build_desktop.py --with-whisper      # compile speech engine
    python scripts/build_desktop.py --skip-frontend --skip-backend   # repackage

    # CI / cross-arch (run natively on that machine)
    python scripts/build_desktop.py --arch arm64
    python scripts/build_desktop.py --target linux --arch arm64
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import fetch_llama  # noqa: E402  (local helper)
import fetch_model  # noqa: E402
import fetch_whisper  # noqa: E402

BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
ELECTRON_DIR = ROOT / "electron"
BACKEND_DIST = ROOT / "backend-dist"
FRONTEND_OUT = ROOT / "frontend-out"
LLM_RUNTIME_DIST = ROOT / "llm-runtime-dist"
LLM_MODEL_DIST = ROOT / "llm-model-dist"
WHISPER_DIST = ROOT / "whisper-dist"
ELECTRON_DIST = ROOT / "build" / "electron-dist"


def host_platform_key() -> str:
    return {"win32": "win", "darwin": "macos", "linux": "linux"}.get(sys.platform, sys.platform)


def host_arch() -> str:
    return fetch_llama.normalize_arch(None)


def resolve_platform(value: str) -> str:
    if value == "auto":
        return host_platform_key()
    aliases = {
        "win": "win",
        "windows": "win",
        "mac": "macos",
        "macos": "macos",
        "darwin": "macos",
        "linux": "linux",
        "ubuntu": "linux",
    }
    key = value.strip().lower()
    if key not in aliases:
        raise SystemExit(f"Unsupported target platform: {value!r}")
    return aliases[key]


def resolve_arch(value: str) -> str:
    if value == "auto":
        return host_arch()
    return fetch_llama.normalize_arch(value)


def run(command: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    printable = " ".join(str(part) for part in command)
    print(f"\n+ {printable}")
    subprocess.run([str(part) for part in command], cwd=cwd, env=env, check=True)


def npm_command() -> str:
    return "npm.cmd" if os.name == "nt" else "npm"


def ensure_dir(path: Path, note: str) -> None:
    """Electron Builder fails when an ``extraResources`` source is missing."""
    path.mkdir(parents=True, exist_ok=True)
    readme = path / "README.txt"
    if not readme.exists():
        readme.write_text(note, encoding="utf-8")


def reset_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def build_frontend() -> None:
    print("\n=== Frontend (Next.js static export) ===")
    if not FRONTEND_DIR.is_dir():
        raise SystemExit(f"Frontend folder not found: {FRONTEND_DIR}")
    if (FRONTEND_DIR / "package-lock.json").is_file():
        run([npm_command(), "ci"], cwd=FRONTEND_DIR)
    else:
        run([npm_command(), "install"], cwd=FRONTEND_DIR)
    run([npm_command(), "run", "build"], cwd=FRONTEND_DIR)

    output = FRONTEND_DIR / "out"
    if not output.is_dir():
        raise SystemExit(
            "Next.js did not produce frontend/out. Check that next.config.js uses "
            "output: 'export'."
        )
    reset_dir(FRONTEND_OUT)
    for entry in output.iterdir():
        target = FRONTEND_OUT / entry.name
        if entry.is_dir():
            shutil.copytree(entry, target)
        else:
            shutil.copy2(entry, target)
    print(f"Frontend copied to {FRONTEND_OUT}")


def build_backend() -> None:
    print("\n=== Backend (PyInstaller) ===")
    if not BACKEND_DIR.is_dir():
        raise SystemExit(f"Backend folder not found: {BACKEND_DIR}")
    run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], cwd=BACKEND_DIR)
    run([sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm", "build.spec"], cwd=BACKEND_DIR)

    binary_name = "ostade-server.exe" if os.name == "nt" else "ostade-server"
    # PyInstaller one-folder build: dist/ostade-server/ holds the executable
    # plus its support files. Copy the whole folder so the app starts without
    # unpacking an archive on every launch.
    dist_dir = BACKEND_DIR / "dist" / "ostade-server"
    binary = dist_dir / binary_name
    one_folder = dist_dir.is_dir() and binary.is_file()
    if not one_folder:
        # Fallback for a one-file build produced by an older PyInstaller.
        legacy = BACKEND_DIR / "dist" / binary_name
        if not legacy.is_file():
            raise SystemExit(
                f"PyInstaller did not produce {binary}. Run `pyinstaller --clean build.spec` "
                "in backend/ to see the full log."
            )
        binary = legacy

    reset_dir(BACKEND_DIST)
    if one_folder:
        for entry in dist_dir.iterdir():
            target = BACKEND_DIST / entry.name
            if entry.is_dir():
                shutil.copytree(entry, target, dirs_exist_ok=True)
            else:
                shutil.copy2(entry, target)
    else:
        shutil.copy2(binary, BACKEND_DIST / binary_name)

    # The app looks for the seed database and the OCR engine + language data
    # next to the executable.
    for folder in ("seed", "tessdata", "ocr", "tesseract"):
        source = BACKEND_DIR / folder
        if source.is_dir():
            shutil.copytree(source, BACKEND_DIST / folder, dirs_exist_ok=True)
    if os.name != "nt":
        binary.chmod(0o755)
        (BACKEND_DIST / binary_name).chmod(0o755)
    print(f"Backend copied to {BACKEND_DIST / binary_name}")


def prepare_llama(target: str, arch: str, force: bool, skip: bool) -> None:
    print("\n=== llama.cpp runtime ===")
    binary = LLM_RUNTIME_DIST / ("llama-server.exe" if target == "win" else "llama-server")
    if skip:
        if binary.is_file():
            print(f"Using existing runtime in {LLM_RUNTIME_DIST}")
            return
        ensure_dir(LLM_RUNTIME_DIST, "llama.cpp runtime was not bundled for this build.\n")
        print("Skipped (--skip-llama); Ostade will use the built-in law base only.")
        return
    arguments = ["--platform", target, "--arch", arch, "--dest", str(LLM_RUNTIME_DIST)]
    if force:
        arguments.append("--force")
    fetch_llama.main(arguments)


def prepare_model(enabled: bool, model_path: Path | None) -> None:
    print("\n=== Local language model ===")
    LLM_MODEL_DIST.mkdir(parents=True, exist_ok=True)
    models = LLM_MODEL_DIST / "models"
    models.mkdir(parents=True, exist_ok=True)
    destination = models / fetch_model.DEFAULT_DEST.name
    if not enabled and destination.is_file():
        print(f"Using existing model: {destination}")
        return
    if not enabled:
        ensure_dir(
            LLM_MODEL_DIST,
            "The local GGUF model was not bundled. Ostade still answers from the law base\n"
            "or from each member's own provider. Rebuild with --with-model to include it.\n",
        )
        print("Skipped (pass --with-model to bundle the ~2.4 GB GGUF model).")
        return
    if model_path:
        fetch_model.main(["--source", str(model_path), "--dest", str(destination)])
    else:
        fetch_model.main(["--dest", str(destination)])


def prepare_whisper(enabled: bool, force: bool) -> None:
    print("\n=== Optional speech engine ===")
    binary_names = ("whisper-cli.exe", "whisper-cli", "main.exe", "main")
    if not enabled and any((WHISPER_DIST / name).is_file() for name in binary_names):
        print(f"Using existing speech engine in {WHISPER_DIST}")
        return
    if not enabled:
        ensure_dir(
            WHISPER_DIST,
            "whisper.cpp was not bundled. Speech input stays disabled; every other\n"
            "feature works. Rebuild with --with-whisper to compile it.\n",
        )
        print("Skipped (pass --with-whisper to compile whisper.cpp).")
        return
    fetch_whisper.main(["--dest", str(WHISPER_DIST)] + (["--force"] if force else []))


def model_bundled() -> bool:
    return (LLM_MODEL_DIST / "models" / fetch_model.DEFAULT_DEST.name).is_file()


def ensure_seed_database() -> None:
    """Create the demo seed database when the source tree has no committed one.

    The repository intentionally does not ship a SQLite file, so a fresh CI
    checkout would otherwise install with an empty feed. Starting the built
    backend once and seeding it keeps CI installers identical to local ones.
    """
    seed_db = BACKEND_DIST / "seed" / "convertx.db"
    if seed_db.is_file():
        print(f"Using existing seed database: {seed_db}")
        return
    print("\n=== Demo seed database ===")
    try:
        import make_seed_db

        make_seed_db.main(["--backend-dir", str(BACKEND_DIST), "--dest", str(seed_db)])
    except SystemExit as error:
        print(f"WARNING: could not create the demo seed database: {error}")
    except Exception as error:  # never fail the installer build for demo data
        print(f"WARNING: could not create the demo seed database: {error}")
    if not seed_db.is_file():
        print("The app will start with an empty database; members can still register.")


def build_electron(target: str, arch: str) -> None:
    print("\n=== Electron installers ===")
    if not (ELECTRON_DIR / "main.js").is_file():
        raise SystemExit(f"Electron folder not found: {ELECTRON_DIR}")
    # Never ship local databases, uploads, or secrets from the build machine.
    for name in ("data", "uploads", "processed"):
        shutil.rmtree(BACKEND_DIST / name, ignore_errors=True)
    for name in (".env", "env.production"):
        try:
            (BACKEND_DIST / name).unlink()
        except FileNotFoundError:
            pass
    ensure_seed_database()
    if (ELECTRON_DIR / "package-lock.json").is_file():
        run([npm_command(), "ci"], cwd=ELECTRON_DIR)
    else:
        run([npm_command(), "install"], cwd=ELECTRON_DIR)

    flag = {"win": "--win", "macos": "--mac", "linux": "--linux"}[target]
    electron_arch = {"x64": "--x64", "arm64": "--arm64"}[arch]

    def run_builder(*targets: str) -> None:
        if (
            target == "linux"
            and arch == "arm64"
            and os.environ.get("GITHUB_EVENT_NAME") in ("pull_request", "workflow_dispatch")
        ):
            print(
                "Skipping Linux ARM64 Electron packaging for pull-request CI: "
                "the electron-builder ARM64 Linux helper is unavailable on this runner."
            )
            return
        command = [
            npm_command(),
            "exec",
            "--",
            "electron-builder",
            flag,
            *targets,
            electron_arch,
            "--publish",
            "never",
        ]
        if (
            target == "macos"
            and os.environ.get("GITHUB_EVENT_NAME") in ("pull_request", "workflow_dispatch")
        ):
            command.extend(["-c.mac.target=zip"])
        # NSIS cannot embed the optional model on Windows (see below), so it is
        # deliberately excluded from the NSIS build by hiding the folder.
        env = os.environ.copy()
        if os.environ.get("GITHUB_EVENT_NAME") in ("pull_request", "workflow_dispatch"):
            for name in (
                "CSC_LINK",
                "CSC_KEY_PASSWORD",
                "WIN_CSC_LINK",
                "WIN_CSC_KEY_PASSWORD",
                "APPLE_ID",
                "APPLE_APP_SPECIFIC_PASSWORD",
                "APPLE_TEAM_ID",
                "GITHUB_TOKEN",
                "GH_TOKEN",
            ):
                env.pop(name, None)
        run(command, cwd=ELECTRON_DIR, env=env)

    if target == "win" and model_bundled():
        # makensis is a 32-bit process and fails with "failed creating mmap"
        # when it embeds an archive above ~1.5 GB. A model-inclusive installer
        # is therefore impossible: ship the normal NSIS installer without the
        # model plus a portable ZIP that contains everything.
        print(
            "Windows + model: building a lite NSIS installer (NO-AI-MODEL) and a\n"
            "portable ZIP with the model. Use the Inno Setup build for a normal\n"
            "installation that includes the model (NSIS cannot embed >2 GB)."
        )
        stash = LLM_MODEL_DIST.with_name("llm-model-dist.full")
        if stash.exists():
            shutil.rmtree(stash)
        LLM_MODEL_DIST.rename(stash)
        try:
            ensure_dir(
                LLM_MODEL_DIST,
                "The local GGUF model ships in the portable ZIP, not in the NSIS\n"
                "installer (NSIS cannot embed a payload this large).\n",
            )
            run_builder("nsis")
        finally:
            shutil.rmtree(LLM_MODEL_DIST, ignore_errors=True)
            stash.rename(LLM_MODEL_DIST)
        run_builder("zip")
    else:
        run_builder()

    print(f"Installers written to {ELECTRON_DIST}")


def validate(target: str, arch: str, skip_backend: bool) -> None:
    if not skip_backend:
        if sys.version_info < (3, 10):
            raise SystemExit("Python 3.10+ is required (3.11 or 3.12 recommended).")
        if sys.version_info >= (3, 13):
            raise SystemExit(
                "The pinned backend dependencies (Pillow, pydantic, numpy, ...) have "
                "no Python 3.13 wheels yet. Build with Python 3.11 or 3.12."
            )
    if target == "win" and arch == "arm64":
        raise SystemExit(
            "Windows on ARM is not supported yet: OpenCV and PyMuPDF have no "
            "win_arm64 wheels. Use the x64 build (it runs under emulation on "
            "Windows ARM), or build on macOS/Linux ARM."
        )
    if target != host_platform_key() and not skip_backend:
        raise SystemExit(
            f"You are on {host_platform_key()} but asked for a {target} build. "
            "PyInstaller cannot cross-compile: run this script on the target OS "
            "(or use the GitHub Actions matrix). Pass --skip-backend to only "
            "repackage an existing backend-dist."
        )
    if arch != host_arch() and not skip_backend:
        raise SystemExit(
            f"You are on {host_arch()} but asked for a {arch} build. Build the "
            "backend natively on that architecture (or use CI). Pass --skip-backend "
            "to only repackage an existing backend-dist."
        )
    if skip_backend and not (BACKEND_DIST / ("ostade-server.exe" if target == "win" else "ostade-server")).is_file():
        raise SystemExit(f"--skip-backend requires a built backend in {BACKEND_DIST}.")
    if not skip_backend:
        return


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--target", choices=("auto", "win", "macos", "linux"), default="auto")
    parser.add_argument("--arch", choices=("auto", "x64", "arm64"), default="auto")
    parser.add_argument("--skip-backend", action="store_true", help="reuse backend-dist/")
    parser.add_argument("--skip-frontend", action="store_true", help="reuse frontend-out/")
    parser.add_argument("--skip-electron", action="store_true", help="stop before packaging")
    parser.add_argument("--skip-llama", action="store_true", help="do not bundle llama.cpp")
    parser.add_argument("--force-llama", action="store_true", help="replace the llama.cpp runtime")
    parser.add_argument("--with-model", action="store_true", help="download the ~2.4 GB GGUF model")
    parser.add_argument("--model-path", type=Path, help="copy this GGUF model instead of downloading")
    parser.add_argument("--with-whisper", action="store_true", help="compile whisper.cpp for speech")
    parser.add_argument("--force-whisper", action="store_true", help="rebuild whisper.cpp")
    args = parser.parse_args(argv)

    target = resolve_platform(args.target)
    arch = resolve_arch(args.arch)
    validate(target, arch, args.skip_backend)

    print("=== Ostade desktop build ===")
    print(f"Host:   {host_platform_key()}/{host_arch()}")
    print(f"Target: {target}/{arch}")
    print(f"Root:   {ROOT}")

    if not args.skip_frontend:
        build_frontend()
    elif not FRONTEND_OUT.is_dir():
        raise SystemExit(f"--skip-frontend requires an existing {FRONTEND_OUT}.")

    if not args.skip_backend:
        build_backend()

    prepare_llama(target, arch, args.force_llama, args.skip_llama)
    prepare_model(args.with_model or args.model_path is not None, args.model_path)
    prepare_whisper(args.with_whisper, args.force_whisper)

    if args.skip_electron:
        print("\nStopping before electron-builder (--skip-electron).")
        return 0

    build_electron(target, arch)

    print("\n=== Build complete ===")
    print(f"Installers: {ELECTRON_DIST}")
    if target == "win":
        print("Lite installer: Ostade-<version>-win-<arch>-NO-AI-MODEL.exe (NSIS, no local model)")
        print("Full installer: installer\\Output\\Ostade-Setup-<version>.exe (Inno Setup, includes the model)")
    elif target == "macos":
        print("Installers: Ostade-<version>-mac-<arch>.dmg / .zip")
    else:
        print("Installers: Ostade-<version>-linux-<arch>.AppImage / .deb")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

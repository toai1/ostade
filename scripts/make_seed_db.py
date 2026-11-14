#!/usr/bin/env python3
"""Create the demo seed database that ships inside the desktop installers.

The source tree deliberately contains no SQLite file: a committed database is a
binary blob that drifts from the models and can accidentally carry local data.
Instead this helper

1. starts the freshly built backend in a throw-away data folder,
2. runs ``scripts/seed_mizan.py`` against it (the same script developers use),
3. copies the resulting database to ``backend-dist/seed/convertx.db``.

The packaged backend restores that file on first launch (see
``Settings.model_post_init``), so a new install starts with the demo lawyers,
posts and comments instead of an empty feed.

Usage::

    python scripts/make_seed_db.py                        # backend-dist/seed
    python scripts/make_seed_db.py --dest /tmp/seed.db    # custom location

It is called automatically by ``scripts/build_desktop.py`` when no seed file is
present, and does nothing when one already exists.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = Path(__file__).resolve().parent
DEFAULT_BACKEND_DIST = ROOT / "backend-dist"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def backend_binary(backend_dir: Path) -> Path:
    suffix = ".exe" if os.name == "nt" else ""
    names = (f"ostade-server{suffix}", f"convertx-server{suffix}")
    for name in names:
        for candidate in (backend_dir / name, backend_dir / name.removesuffix(".exe")):
            if candidate.is_file():
                return candidate
    raise SystemExit(
        f"Backend executable not found in {backend_dir} (looked for {', '.join(names)})."
    )


def wait_for_health(base_url: str, process: subprocess.Popen, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    url = f"{base_url}/health"
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, OSError, ValueError):
            pass
        time.sleep(0.5)
    return False


def stop(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    try:
        process.terminate()
    except OSError:
        pass
    try:
        process.wait(timeout=15)
    except subprocess.TimeoutExpired:
        try:
            process.kill()
        except OSError:
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--backend-dir", type=Path, default=DEFAULT_BACKEND_DIST)
    parser.add_argument("--dest", type=Path, help="default: <backend-dir>/seed/convertx.db")
    parser.add_argument("--timeout", type=float, default=180.0, help="seconds to wait for the backend")
    parser.add_argument("--force", action="store_true", help="replace an existing seed database")
    args = parser.parse_args(argv)

    backend_dir = args.backend_dir.resolve()
    destination = (args.dest or (backend_dir / "seed" / "convertx.db")).resolve()
    if destination.is_file() and not args.force:
        print(f"Seed database already exists: {destination}")
        return 0

    binary = backend_binary(backend_dir)
    seed_script = SCRIPTS / "seed_mizan.py"
    if not seed_script.is_file():
        raise SystemExit(f"Seed script not found: {seed_script}")

    work = Path(tempfile.mkdtemp(prefix="ostade-seed-"))
    data_dir = work / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    log_path = work / "backend.log"

    env = {
        **os.environ,
        "IS_DESKTOP": "true",
        "OSTADE_DATA_DIR": str(data_dir),
        "PORT": str(port),
        "REDIS_URL": "",
        # A throw-away signing key keeps the build machine's secrets out of the
        # process; the tokens only live for the few seconds of seeding.
        "SECRET_KEY": os.urandom(48).hex(),
        "REGISTRATION_OPEN": "true",
        "VERIFY_LAWYERS": "false",
        # seed_mizan.py registers five members; stay clear of the auth limiter.
        "AUTH_RATE_LIMIT_PER_MINUTE": "1000",
    }
    frontend = ROOT / "frontend-out"
    if frontend.is_dir():
        env["FRONTEND_DIR"] = str(frontend)

    # When replacing an existing seed, hide it first: the packaged backend
    # restores <backend>/seed/convertx.db into its data folder on startup, so
    # leaving it in place would make the seeder add duplicate demo posts.
    seed_path = backend_dir / "seed" / "convertx.db"
    stash: Path | None = None
    if seed_path.is_file():
        stash = work / "previous-seed.db"
        shutil.move(str(seed_path), str(stash))

    print(f"Starting backend for seeding: {binary}")
    process = None
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    try:
        try:
            with log_path.open("wb") as log:
                process = subprocess.Popen(
                    [str(binary)],
                    cwd=str(work),
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    creationflags=creation_flags,
                )
                if not wait_for_health(base_url, process, args.timeout):
                    raise SystemExit(
                        "The backend did not become ready while creating the seed database. "
                        f"See {log_path}."
                    )

                print("Backend ready - running seed_mizan.py")
                result = subprocess.run(
                    [sys.executable, str(seed_script), "--base", base_url],
                    cwd=str(ROOT),
                    env=env,
                )
                if result.returncode != 0:
                    raise SystemExit(f"seed_mizan.py failed with exit code {result.returncode}.")
        finally:
            if process is not None:
                stop(process)

        database = data_dir / "convertx.db"
        if not database.is_file():
            raise SystemExit(f"The backend did not create a database at {database}.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(database, destination)
    except BaseException:
        # Leave the previous seed untouched when generation fails.
        if stash is not None and stash.is_file():
            seed_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(stash), str(seed_path))
        raise
    else:
        if stash is not None and stash.is_file():
            if seed_path.resolve() == destination:
                stash.unlink()
            else:
                # A custom --dest was written; keep the original seed as it was.
                seed_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(stash), str(seed_path))
    finally:
        shutil.rmtree(work, ignore_errors=True)

    print(f"Seed database written to {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env bash
# Ostade desktop build (macOS / Linux wrapper).
#
# The real orchestrator is scripts/build_desktop.py so the exact same steps run
# on Windows, macOS and Linux.
#
#   ./scripts/build_all.sh
#   ./scripts/build_all.sh --with-model --with-whisper
#   ./scripts/build_all.sh --arch arm64
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

PYTHON="${PYTHON:-python3}"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
  PYTHON=python
fi
if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "Python 3.11 or 3.12 is required (3.13 is not supported by the pinned native dependencies)." >&2
  exit 1
fi

exec "$PYTHON" "$ROOT_DIR/scripts/build_desktop.py" "$@"

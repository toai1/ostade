# Building Ostade for Windows, macOS and Linux (x64 + arm64)

Ostade ships as an Electron desktop app that bundles three native pieces:

| Piece | Built with | Cross-compiles? |
|-------|------------|-----------------|
| Python backend (`convertx-server`) | PyInstaller | **No** — build on the target OS/CPU |
| Electron shell + installers | electron-builder | Partly; native is reliable |
| llama.cpp runtime (`llama-server`) | Prebuilt nightly download | Yes (any host can download any asset) |

Because the backend cannot be cross-compiled, every OS/architecture gets its
own native build. The orchestrator below runs all the steps in order, and the
GitHub Actions matrix in `.github/workflows/desktop.yml` does the same on real
runners.

## Quick start

```bash
# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -File scripts\build_all.ps1

# macOS / Linux
./scripts/build_all.sh
```

Both wrappers call `scripts/build_desktop.py`, so all flags are identical:

```bash
# Include the optional 2.4 GB local model (Ostade works fully offline)
python scripts/build_desktop.py --with-model
# or reuse a model you already downloaded
python scripts/build_desktop.py --model-path /path/to/model.gguf

# Compile the optional whisper.cpp speech engine
python scripts/build_desktop.py --with-whisper

# Repackage only (reuse existing backend-dist/ and frontend-out/)
python scripts/build_desktop.py --skip-backend --skip-frontend

# Build for a different CPU on the same OS (native toolchain required)
python scripts/build_desktop.py --arch arm64
python scripts/build_desktop.py --target macos --arch arm64
```

`python scripts/build_desktop.py --help` lists every option.

## Prerequisites

Common:

- Python 3.11 or 3.12 (3.13 is not supported yet because several pinned
  native dependencies have no 3.13 wheels) with `pip`
- Node.js 18+ (20 recommended) with `npm`
- Git (only needed for `--with-whisper`)

Windows:

- Visual Studio Build Tools with the "Desktop development with C++" workload
  (PyInstaller and whisper.cpp need the MSVC runtime)
- Optional: Inno Setup 6 only if you still use the legacy
  `installer/convertx-installer.iss`. The primary Windows installer is NSIS and
  is produced by electron-builder automatically.
- Optional: Tesseract OCR + Poppler (`pdfinfo`) on `PATH` for OCR and PDF
  preview. Ostade detects them but does not require them to build.

macOS:

- Xcode Command Line Tools: `xcode-select --install`
- For arm64 builds, run on an Apple Silicon Mac (or use the `macos-14` runner)
- Optional: `brew install poppler tesseract` for OCR features

Linux:

- `build-essential`, `python3-dev`, `libfuse2` (AppImage), `rpm`, `fakeroot`
- Optional: `poppler-utils`, `tesseract-ocr`

## What the build produces

```
backend-dist/convertx-server[.exe]   PyInstaller one-folder backend (+ support files)
backend-dist/seed/convertx.db        demo data restored on first launch
frontend-out/                        static Next.js export
llm-runtime-dist/                    llama.cpp CPU runtime
llm-model-dist/models/*.gguf         optional local model
whisper-dist/                        optional speech engine
build/electron-dist/
  Ostade-1.1.0-win-x64.exe            Windows NSIS installer (no model)
  Ostade-1.1.0-win-x64.zip            Windows portable ZIP (model when included)
  Ostade-1.1.0-mac-x64.dmg / .zip     macOS disk image + zip
  Ostade-1.1.0-mac-arm64.dmg / .zip
  Ostade-1.1.0-linux-x64.AppImage      Linux AppImage
  Ostade-1.1.0-linux-x64.deb           Debian / Ubuntu package
  Ostade-1.1.0-linux-arm64.AppImage
  Ostade-1.1.0-linux-arm64.deb
```

Artifact names come from `electron/package.json`
(`artifactName: Ostade-${version}-${os}-${arch}.${ext}`).

The source tree contains no database. When `backend-dist/seed/convertx.db` is
missing, the build starts the freshly built backend in a temporary folder, runs
`scripts/seed_mizan.py` against it and stores the result in that folder. The
installed app copies it into its writable data directory on first launch, so a
fresh CI build ships the same demo members and feed as a local build. Set
`--skip-electron` to stop before this step.

## Platform details

### Runtime binaries

`scripts/fetch_llama.py` downloads the CPU build from the llama.cpp nightly
releases and flattens the archive into `llm-runtime-dist/`. The default tag is
`b12110`; override it with `--tag`/`LLAMA_TAG` or ask for the newest nightly
with `--latest`:

```bash
python scripts/fetch_llama.py --check                  # show resolved asset
python scripts/fetch_llama.py --latest
python scripts/fetch_llama.py --platform macos --arch arm64 --force
python scripts/fetch_llama.py --archive llama.zip      # offline machine
```

Asset mapping (checked against the nightly release naming scheme):

| Target | Asset |
|--------|-------|
| Windows x64 | `llama-<tag>-bin-win-cpu-x64.zip` |
| Windows arm64 | `llama-<tag>-bin-win-cpu-arm64.zip` |
| macOS x64 | `llama-<tag>-bin-macos-x64.tar.gz` |
| macOS arm64 | `llama-<tag>-bin-macos-arm64.tar.gz` |
| Linux x64 | `llama-<tag>-bin-ubuntu-x64.tar.gz` |
| Linux arm64 | `llama-<tag>-bin-ubuntu-arm64.tar.gz` |

GPU builds (CUDA/Vulkan/ROCm/SYCL) are deliberately skipped: the CPU build runs
on every machine and keeps the installer portable. On macOS the downloader
ad-hoc signs the binaries (`codesign --sign -`) and clears the quarantine flag
so they run inside the hardened-runtime app bundle.

### Local model (optional)

The model is not required to build. Without it Ostade answers from the bundled
law base or from each member's own provider. To bundle it:

```bash
python scripts/fetch_model.py --check
python scripts/fetch_model.py                       # ~2.4 GB from Hugging Face
python scripts/fetch_model.py --sha256 <digest>     # verify a release download
```

The file lands in `llm-model-dist/models/qwen3-4b-instruct-2507-q4_k_m.gguf`,
which is exactly where `electron/main.js` looks for it. The file keeps the
upstream `qwen3-4b` name for compatibility, while the interface calls it
**Ostade Core 4B**. CI builds on tags with `--with-model`; pull-request builds
skip it to save bandwidth.

Members who prefer their own runtime can add a local OpenAI-compatible server
in **Ostade → AI provider → Local software** (Ollama, LM Studio, llama.cpp,
vLLM, Jan, KoboldCpp). The app probes the server's `/models` endpoint on a
loopback or private address and offers the returned ids; no cloud request is
made.

On Windows the model is shipped **outside** the NSIS installer: `makensis` is a
32-bit program and aborts with `failed creating mmap` when it embeds an archive
larger than about 1.5 GB. When `--with-model` is used on Windows the build
therefore produces two artifacts:

- `Ostade-1.1.0-win-x64.exe` — normal installer without the model (Ostade still
  works from the law base or a member's own provider).
- `Ostade-1.1.0-win-x64.zip` — portable build that contains the model. Unzip it
  anywhere and run `Ostade.exe`.

macOS and Linux installers can include the model normally.

### Performance and resource use

The desktop app is tuned to stay usable on a normal laptop, and Fast mode keeps
it light by default:

- **No model at startup.** Fast mode never spawns llama-server; answers come
  from the curated law base and the saved web cache. The **Fast / AI on** switch
  in Ostade is the only thing that starts the model.
- **Idle unload.** After 2 minutes without a question the local model is
  stopped again, releasing roughly 2-3 GB. Switching back to Fast stops it
  immediately. The next AI-on question reloads it (the first answer after that
  is slower). Closing the last window on macOS also stops it.
- **Capped CPU use.** Generation and prompt processing are limited to
  `min(4, cores / 2)` threads, batch sizes are reduced (`-b 1024 -ub 256`) and
  llama-server runs with `--prio -1` (low priority). The rest of the machine
  stays responsive.
- **OCR leaves headroom.** The desktop shell gives the backend's native
  libraries (`OMP_THREAD_LIMIT`, `OPENBLAS_NUM_THREADS`) half the cores, so a
  large scan no longer occupies every CPU.
- **No startup prompt warming.** `warm_llm()` used to pre-process three system
  prompts on every launch. It is now opt-in: set `OSTADE_WARM_LLM=1` (or the legacy `MIZAN_WARM_LLM=1`) in the
  environment when you deliberately want that first-answer speed-up.
- **One-folder backend.** PyInstaller produces `dist/convertx-server/` and the
  build copies it into `backend-dist/`. Starting the app no longer extracts
  several hundred MB to a temp folder on every launch.
- **Quiet UI polling.** The unread badge polls every 30 s, schedule alerts every
  60 s, and both pause while the window is hidden.

On a 4-core/8 GB machine the app needs about 4 GB free only while Ostade is
answering; the rest of the time the Electron shell and the Python backend use a
few hundred MB together.

### Speech (optional)

whisper.cpp publishes no binaries, so `scripts/fetch_whisper.py` compiles it
locally with CMake, copies the CLI and its shared libraries to `whisper-dist/`,
and downloads `ggml-base.bin`. If this step is skipped, speech input is simply
disabled; every other feature works. Build only the model with
`--shell-only`, or copy an existing build with `--from-dir`.

### Where user data lives

Packaged builds never write inside the app bundle. The Electron shell passes
`OSTADE_DATA_DIR` (plus `UPLOAD_DIR`/`PROCESSED_DIR`) pointing at:

| OS | Folder |
|----|--------|
| Windows | `%APPDATA%\Ostade\data` |
| macOS | `~/Library/Application Support/Ostade/data` |
| Linux | `~/.config/Ostade/data` |

Sessions are signed with a per-install `secret.key` created with mode `0600` in
the same user data folder, so they survive restarts and upgrades without a
hard-coded secret.

## Code signing and notarization

Unsigned installers work for local testing but trigger SmartScreen (Windows) or
Gatekeeper (macOS). For distribution:

- **Windows**: obtain a code-signing certificate and set `CSC_LINK` and
  `CSC_KEY_PASSWORD` before running electron-builder.
- **macOS**: set `CSC_LINK`/`CSC_KEY_PASSWORD` plus `APPLE_ID`,
  `APPLE_APP_SPECIFIC_PASSWORD` and `APPLE_TEAM_ID`. electron-builder then
  signs with the hardened runtime (see `electron/entitlements.mac.plist`) and
  notarizes with `notarytool`.
- **Linux**: AppImage/DEB are unsigned; sign the release checksums if needed.

The workflow reads these as repository secrets and still builds unsigned
artifacts when they are absent.

## CI matrix

`.github/workflows/desktop.yml` runs five native jobs:

| Runner | Target |
|--------|--------|
| `windows-latest` | Windows x64 |
| `macos-15-intel` | macOS x64 |
| `macos-15` | macOS arm64 |
| `ubuntu-22.04` | Linux x64 |
| `ubuntu-22.04-arm` | Linux arm64 |

> `macos-13` (x64) and `macos-14` were retired by GitHub in late 2025 / 2026,
> so the matrix uses `macos-15-intel` and `macos-15`.
>
> Windows on ARM is not built yet: OpenCV and PyMuPDF publish no
> `win_arm64` wheels, so a native backend cannot be produced without compiling
> those libraries from source. macOS arm64 and Linux arm64 are fully supported.
> `ubuntu-22.04-arm` is an ARM runner; on private repositories, confirm it is
> available for your plan, otherwise build on real ARM hardware.

Manual runs can enable the model and whisper engine. Pushing a `v*` tag builds
everything with the model and speech engine included and attaches a draft
GitHub Release.

## Windows installers

electron-builder produces the supported NSIS installer. The repository also
contains two Inno Setup projects:

- `convertx_setup.iss` (root) is maintained and packages
  `build\electron-dist\win-unpacked`. Run `build-installer.ps1` to compile it to
  `installer\Output\Ostade-Setup-1.1.0.exe`.
- `installer/convertx-installer.iss` is the older ConvertX project. It targets
  the former `desktop\` layout and `ConvertX.exe`; it is kept for reference
  only. If you need it, update its `Source:` path to
  `..\build\electron-dist\win-unpacked\*` and its executable name to `Ostade.exe`.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `No llama.cpp asset found` | The nightly tag changed naming. Run `--latest --check` or pass `--archive`. |
| `PyInstaller did not produce ...` | Run `pyinstaller --clean build.spec` inside `backend/` and read the log; usually a missing dependency or MSVC runtime. |
| `frontend/out` missing | Confirm `next.config.js` still has `output: 'export'`; run `npm run build` in `frontend/`. |
| App opens then closes on macOS | Re-run the build on macOS so the binaries are ad-hoc signed; unsigned downloaded binaries are killed by Gatekeeper. |
| Speech input unavailable | Build with `--with-whisper` and confirm `whisper-dist/` contains `whisper-cli`/`whisper-cli.exe` and `ggml-base.bin`. |
| OCR unavailable | Install Tesseract (`tesseract-ocr` / `brew install tesseract` / UB-Mannheim build) and Poppler; rebuild is not required. |
| Port 9876 already in use | Close the other Ostade instance; the shell enforces a single instance per user. |

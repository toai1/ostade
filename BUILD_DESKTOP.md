# Building the Ostade Desktop App (Windows)

This is the Windows quick guide. For macOS, Linux, ARM and the full option
reference see [docs/BUILD_CROSS_PLATFORM.md](docs/BUILD_CROSS_PLATFORM.md).

## Prerequisites

1. **Python 3.11 or 3.12** — https://www.python.org/downloads/ (3.13 is not
   supported yet by the pinned native dependencies)
2. **Node.js 18+** — https://nodejs.org/
3. **Visual Studio Build Tools** with "Desktop development with C++"
4. Optional: **Tesseract OCR** — https://github.com/UB-Mannheim/tesseract/wiki
5. Optional: **Poppler** (`pdfinfo` on `PATH`) for PDF preview
6. **Inno Setup 6** for the Windows installer that includes the local model

## Quick build

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_all.ps1
```

The wrapper calls `scripts/build_desktop.py`, which:

1. builds the Next.js static export into `frontend-out/`
2. builds the Python backend into `backend-dist/convertx-server.exe`
3. downloads the llama.cpp CPU runtime into `llm-runtime-dist/`
4. creates the optional `llm-model-dist/` and `whisper-dist/` folders
5. builds the Electron app and the lite NSIS installer into `build/electron-dist/`

Useful flags:

```powershell
# Bundle the ~2.4 GB local model so Ostade works fully offline
powershell -File scripts\build_all.ps1 -WithModel

# Compile the optional speech engine (requires CMake + MSVC)
powershell -File scripts\build_all.ps1 -WithWhisper

# Windows on ARM
powershell -File scripts\build_all.ps1 -Arch arm64

# Repackage without rebuilding the backend/frontend
powershell -File scripts\build_all.ps1 -SkipBackend -SkipFrontend
```

The same options are available directly:

```powershell
python scripts\build_desktop.py --with-model --with-whisper
python scripts\fetch_llama.py --check
python scripts\fetch_model.py --check
```

## Outputs

| File | Description |
|------|-------------|
| `backend-dist\convertx-server.exe` | Standalone Python backend (one-folder build) |
| `backend-dist\seed\convertx.db` | Demo members and feed restored on first launch (generated, not committed) |
| `frontend-out\` | Static frontend HTML/JS/CSS |
| `llm-runtime-dist\` | llama.cpp CPU runtime |
| `llm-model-dist\models\*.gguf` | Optional local model |
| `build\electron-dist\Ostade-1.1.0-win-x64-NO-AI-MODEL.exe` | Lite Windows installer (NSIS, **no local model**) |
| `build\electron-dist\Ostade-1.1.0-win-x64.zip` | Portable build (contains the model when `-WithModel` is used) |
| `build\electron-dist\win-unpacked\` | Unpacked app (used by the Inno Setup script) |
| `installer\Output\Ostade-Setup-1.1.0.exe` | **Recommended Windows installer (Inno Setup, includes the model)** |

## Clean source archive

`scripts\make_source_zip.py` produces the source release that ships next to the
installers:

```powershell
python scripts\make_source_zip.py
```

It writes `build\Ostade-1.1.0-source.zip` containing the buildable source tree
only. `node_modules`, `frontend\out`, `frontend-out`, build/dist folders,
SQLite databases, downloaded models, caches, logs, binaries and `.env` files are
excluded; `*.env.example` templates stay in.

## Windows installers

Two Windows artifacts exist, and they are **not** interchangeable:

| Artifact | Contains Ostade's local AI model? | Use it when |
| --- | --- | --- |
| `installer\Output\Ostade-Setup-<version>.exe` (Inno Setup) | **Yes** (~2.7 GB) | Normal installation. This is the recommended Windows installer. |
| `build\electron-dist\Ostade-<version>-win-x64.zip` | **Yes** | Portable copy; unzip and run `Ostade.exe`. |
| `build\electron-dist\Ostade-<version>-win-x64-NO-AI-MODEL.exe` (NSIS) | No (~290 MB) | **Do not use for Ostade offline.** NSIS cannot embed the >2 GB payload, so this installer has no Ostade Core model and Ostade falls back to the built-in law base (or a local server you add yourself). |

The NSIS installer is deliberately named `NO-AI-MODEL`. If Ostade answers
every question with `ALGERIAN LAW BASE` / `Match 35%`, the app was installed
from that lite NSIS build (or the model folder is missing). Install the Inno
Setup build or use the portable ZIP instead.

`build-installer.ps1` builds the unpacked app and compiles the Inno Setup
installer; `convertx_setup.iss` is the maintained Inno project. Installing the
Inno build over a previous NSIS install is safe: it installs per-user in
`%LOCALAPPDATA%\Programs\Ostade` without UAC.

The older `installer\convertx-installer.iss` targets the former `desktop\`
layout and `ConvertX.exe`; it is kept for reference only. To reuse it, change its
`Source:` path to `..\build\electron-dist\win-unpacked\*` and its executable
name to `Ostade.exe` first.

## Development

Run the backend from source and the frontend dev server:

```powershell
# Terminal 1
cd backend
$env:IS_DESKTOP="true"
$env:PORT="9876"
uvicorn main:app --port 9876

# Terminal 2
cd frontend
npm run dev
```

Or start the full shell in development (it falls back to `python main.py` when
`backend-dist\convertx-server.exe` does not exist):

```powershell
cd electron
npm install
npm start
```

## Troubleshooting

- **`VCRUNTIME140.dll` not found** — install the Visual C++ Redistributable:
  https://aka.ms/vs/17/release/vc_redist.x64.exe
- **PyInstaller fails** — run `pyinstaller --clean build.spec` in `backend\` and
  read the log; usually a missing hidden import or MSVC runtime.
- **OCR not working** — install Tesseract and make sure `tesseract` is on
  `PATH` or in `backend\tessdata`.
- **Port 9876 already in use** — close the other Ostade instance; the shell
  enforces a single instance per user.

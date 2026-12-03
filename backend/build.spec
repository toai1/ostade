# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller recipe for the Ostade backend.

This spec is intentionally platform-neutral: it is executed on the operating
system that will run the binary (PyInstaller cannot cross-compile), and it only
adds the Windows runtime DLLs / icon when building on Windows.

Build it with:

    pyinstaller --clean build.spec

The result is the ``dist/ostade-server/`` folder (one-folder build); the
cross-platform build script copies its contents into ``backend-dist/``. The
folder contains ``ostade-server`` (``ostade-server.exe`` on Windows) plus
the support files it needs.
"""

import os
import sys

from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

# Visual C++ runtime DLLs are only relevant (and only present) on Windows.
windows_binaries = []
if sys.platform == "win32":
    for dll in ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
        if os.path.isfile(dll):
            windows_binaries.append((dll, "."))

# Optional data shipped next to the backend (seed database, OCR data, ...).
extra_datas = []
for folder in ("seed", "tessdata", "ocr", "tesseract"):
    if os.path.isdir(folder):
        extra_datas.append((folder, folder))

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=windows_binaries,
    datas=[
        ("app", "app"),
        *extra_datas,
    ],
    hiddenimports=[
        "uvicorn",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.middleware",
        "uvicorn.middleware.wsgi",
        "sqlalchemy",
        "sqlalchemy.ext.asyncio",
        "sqlalchemy.sql",
        "sqlalchemy.orm",
        "aiosqlite",
        "pytesseract",
        "cv2",
        "PIL",
        "PIL.Image",
        "PIL.ImageOps",
        "PIL.ImageDraw",
        "PyPDF2",
        "pikepdf",
        "reportlab",
        "numpy",
        "jwt",
        "jwt.exceptions",
        "jose",
        "passlib",
        "passlib.handlers",
        "passlib.handlers.bcrypt",
        "multipart",
        "python_multipart",
        "pydantic",
        "pydantic_settings",
        "aiofiles",
        "pdf2docx",
        "fitz",
        "pymupdf",
        "httpx",
        "python_docx",
        "docx",
        "openpyxl",
        "edge_tts",
        "aiohttp",
        "certifi",
        "tabulate",
        # Edge TTS loads its voice/audio submodules lazily; collect them all so
        # the frozen backend can speak Arabic/French/English offline-ready.
        *collect_submodules("edge_tts"),
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "scipy",
        "sympy",
        "notebook",
        "jupyter",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# One-folder build: the backend starts immediately instead of unpacking a few
# hundred MB to a temp folder on every launch, and there is no repeated disk
# churn (which was especially painful on Windows Defender and slow disks).
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ostade-server",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="icon.ico" if sys.platform == "win32" and os.path.isfile("icon.ico") else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ostade-server",
)

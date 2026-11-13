# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_data_files, collect_submodules


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('app', 'app')] + collect_data_files('certifi'),
    hiddenimports=['uvicorn', 'uvicorn.logging', 'uvicorn.loops.auto', 'uvicorn.protocols.http.auto', 'uvicorn.protocols.websockets.auto', 'sqlalchemy.ext.asyncio', 'aiosqlite', 'pytesseract', 'cv2', 'PIL', 'PIL.Image', 'PIL.ImageOps', 'PIL.ImageDraw', 'PyPDF2', 'pikepdf', 'reportlab', 'numpy', 'python_multipart', 'pydantic_settings', 'aiofiles', 'httpx', 'pdf2image', 'python_docx', 'docx', 'openpyxl', 'fitz', 'pymupdf', 'jwt', 'passlib.handlers.bcrypt', 'multipart', 'edge_tts', 'aiohttp', 'certifi', 'tabulate'] + collect_submodules('edge_tts'),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'scipy'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='convertx-server',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

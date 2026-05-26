# PyInstaller spec — dekkr-essentia-bridge
# Usage : pyinstaller build.spec

import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

block_cipher = None

# Essentia binaries
essentia_datas = collect_data_files("essentia")
essentia_binaries = collect_dynamic_libs("essentia")

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=essentia_binaries,
    datas=essentia_datas,
    hiddenimports=[
        "essentia",
        "essentia.standard",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.asyncio",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        "fastapi",
        "pystray._win32",
        "PIL._tkinter_finder",
        "win32api",
        "win32con",
        "winreg",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["matplotlib", "scipy", "sklearn", "torch", "tensorflow"],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="dekkr-essentia-bridge",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,      # Pas de fenêtre console
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,          # Remplacer par "assets/icon.ico" si disponible
)

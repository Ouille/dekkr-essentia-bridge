# PyInstaller spec — dekkr-essentia-bridge Lite (librosa)
# Usage : pyinstaller build.spec

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

block_cipher = None

# librosa data files (chroma filters, etc.)
librosa_datas = collect_data_files("librosa")

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=librosa_datas,
    hiddenimports=[
        "librosa",
        "librosa.core",
        "librosa.feature",
        "librosa.beat",
        "librosa.onset",
        "scipy",
        "scipy.ndimage",
        "scipy.signal",
        "soundfile",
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
        "winreg",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["matplotlib", "sklearn", "torch", "tensorflow", "essentia"],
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
    name="dekkr-essentia-bridge-lite",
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
    icon=None,
)

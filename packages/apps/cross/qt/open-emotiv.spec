"""PyInstaller spec for the OpenEmotiv desktop application.

Bundles the PySide6/QML shell, the scientific Python stack, the QML scene,
the bundled STEW replay recordings, and the shipped experiment designs into a
single installable application (.app on macOS, folder/onefile elsewhere).

Build with: uv run pyinstaller open-emotiv.spec --clean --noconfirm
"""

from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

datas = collect_data_files(
    "open_emotiv",
    includes=["qml/**/*", "data/*.npz", "data/*.json", "data/*.md"],
)
datas += [("experiments", "experiments")]

a = Analysis(
    ["src/open_emotiv/__main__.py"],
    pathex=["src"],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "open_emotiv.controllers.session",
        "open_emotiv.controllers.theme",
        "open_emotiv.core.cortex",
        "websocket",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "pytest_qt", "ruff"],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="open-emotiv",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="open-emotiv",
)

import sys

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="OpenEmotiv.app",
        bundle_identifier="ai.open.emotiv",
        info_plist={
            "CFBundleShortVersionString": "0.0.1",
            "NSHighResolutionCapable": True,
            "CFBundleDocumentTypes": [],
        },
    )

if sys.platform == "win32":
    # A portable single-file executable alongside the onedir build (which the
    # MSI installer wraps). Shares the same Analysis, so the cost is only the
    # second packaging pass.
    exe_onefile = EXE(  # noqa: F841
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        [],
        name="open-emotiv-portable",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
    )

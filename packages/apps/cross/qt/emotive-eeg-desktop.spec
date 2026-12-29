"""PyInstaller spec for the Emotive EEG desktop application.

Bundles the PySide6/QML shell, the scientific Python stack, the QML scene,
the bundled STEW replay recordings, and the shipped experiment designs into a
single installable application (.app on macOS, folder/onefile elsewhere).

Build with: uv run pyinstaller emotive-eeg-desktop.spec --clean --noconfirm
"""

from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

datas = collect_data_files(
    "emotive_eeg_desktop",
    includes=["qml/**/*", "data/*.npz", "data/*.json", "data/*.md"],
)
datas += [("experiments", "experiments")]

a = Analysis(
    ["src/emotive_eeg_desktop/__main__.py"],
    pathex=["src"],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "emotive_eeg_desktop.controllers.session",
        "emotive_eeg_desktop.controllers.theme",
        "emotive_eeg_desktop.core.cortex",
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
    name="emotive-eeg-desktop",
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
    name="emotive-eeg-desktop",
)

import sys

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Emotive EEG.app",
        bundle_identifier="ai.emotive.eeg",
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
        name="emotive-eeg-desktop-portable",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
    )

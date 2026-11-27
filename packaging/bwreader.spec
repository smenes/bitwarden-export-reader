# PyInstaller recipe: one standalone executable, Python included.
# Build:  pyinstaller --clean --noconfirm packaging/bwreader.spec
# -*- mode: python -*-

import re
import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent
PACKAGE = ROOT / "src" / "bwreader"
NAME = "BitwardenExportReader"
VERSION = re.search(r'__version__ = "([^"]+)"', (PACKAGE / "__init__.py").read_text()).group(1)
NUMBERS = (*(int(n) for n in re.findall(r"\d+", VERSION)[:3]), 0)

# Shown in Windows under Properties > Details (Windows builds only).
VERSION_INFO = None
if sys.platform == "win32":
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo,
        StringFileInfo,
        StringStruct,
        StringTable,
        VarFileInfo,
        VarStruct,
        VSVersionInfo,
    )

    VERSION_INFO = VSVersionInfo(
        ffi=FixedFileInfo(filevers=NUMBERS, prodvers=NUMBERS),
        kids=[
            StringFileInfo(
                [
                    StringTable(
                        "040904B0",
                        [
                            StringStruct("FileDescription", "Bitwarden Export Reader"),
                            StringStruct("ProductName", "Bitwarden Export Reader"),
                            StringStruct("CompanyName", "Open source, not affiliated with Bitwarden"),
                            StringStruct("FileVersion", VERSION),
                            StringStruct("ProductVersion", VERSION),
                            StringStruct("LegalCopyright", "MIT License"),
                            StringStruct("OriginalFilename", NAME + ".exe"),
                        ],
                    )
                ]
            ),
            VarFileInfo([VarStruct("Translation", [1033, 1200])]),
        ],
    )

# Qt modules the app does not use. Excluding them makes the file smaller and
# guarantees that Qt's network module is not even shipped.
EXCLUDED = [
    "PySide6.QtNetwork",
    "PySide6.QtSvg",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtSql",
    "PySide6.QtTest",
    "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtDBus",
    "PySide6.QtXml",
    "PySide6.QtConcurrent",
    "PySide6.QtPrintSupport",
    "PySide6.QtHelp",
    "PySide6.QtDesigner",
    "PySide6.QtUiTools",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "tkinter",
    "unittest",
    "pydoc",
]

a = Analysis(
    [str(ROOT / "packaging" / "launch.py")],
    pathex=[str(ROOT / "src")],
    datas=[
        (str(PACKAGE / "locales" / "*.json"), "bwreader/locales"),
        (str(PACKAGE / "assets" / "icon.png"), "bwreader/assets"),
    ],
    excludes=EXCLUDED,
    noarchive=False,
)
# Qt plugins and libraries that can use the network (remote display, network
# touch input, network status, TLS). The app never loads them, but we do not
# even ship them. packaging/check_bundle.py verifies the result.
NETWORK_CAPABLE = ("Qt6Network", "qvnc", "qtuiotouch", "networkinformation", "plugins/tls")


def _keep(entry) -> bool:
    return not any(word in entry[0].replace("\\", "/") for word in NETWORK_CAPABLE)


a.binaries = [entry for entry in a.binaries if _keep(entry)]
a.datas = [entry for entry in a.datas if _keep(entry)]  # includes symbolic links

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name=NAME,
    console=False,  # windowed app: no console, so nothing is ever printed anywhere
    upx=False,  # compressed executables trigger more antivirus false alarms
    icon=str(PACKAGE / "assets" / "icon.ico"),
    version=VERSION_INFO,
)

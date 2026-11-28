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
# Linux: Qt's GTK 3 theme plugin would bring the whole GTK 3 stack of the build
# machine into the program, which is fragile on other systems. The app uses
# the XDG portal theme instead (see bwreader.ui.theme.prefer_portal_theme).
UNWANTED = NETWORK_CAPABLE + ("platformthemes/libqgtk3",)


def _keep(entry) -> bool:
    return not any(word in entry[0].replace("\\", "/") for word in UNWANTED)


a.binaries = [entry for entry in a.binaries if _keep(entry)]
a.datas = [entry for entry in a.datas if _keep(entry)]  # includes symbolic links

if sys.platform.startswith("linux"):
    # PyInstaller collected the libraries that the plugins removed above need
    # (Kerberos for Qt6Network, GTK 3 for the theme plugin...). Keep only the
    # libraries still used by what remains: Python extension modules, Qt
    # plugins and libpython, followed through their dependencies.
    from PyInstaller.depend.bindepend import get_imports

    by_name = {Path(dest).name: (dest, src) for dest, src, kind in a.binaries}
    todo = [
        src
        for dest, src, kind in a.binaries
        if kind == "EXTENSION" or "/plugins/" in dest or Path(dest).name.startswith("libpython")
    ]
    used = set()
    while todo:
        src = todo.pop()
        if src in used:
            continue
        used.add(src)
        for name, _path in get_imports(src):
            if Path(name).name in by_name:
                todo.append(by_name[Path(name).name][1])
    unused = {Path(dest).name for dest, src, kind in a.binaries if src not in used}
    print("Not bundled (only needed by removed plugins):", ", ".join(sorted(unused)))
    a.binaries = [entry for entry in a.binaries if entry[1] in used]
    a.datas = [e for e in a.datas if not (e[2] == "SYMLINK" and Path(e[0]).name in unused)]

# The license of this app and of everything bundled above, written next to the
# program and also bundled inside it (the app shows it under "About").
sys.path.insert(0, str(ROOT / "packaging"))
from third_party_licenses import write_licenses  # noqa: E402

LICENSES = Path(DISTPATH) / "LICENSES.txt"
write_licenses(a.binaries + a.datas + a.pure + a.scripts, LICENSES, VERSION)
a.datas.append(("bwreader/LICENSES.txt", str(LICENSES), "DATA"))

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

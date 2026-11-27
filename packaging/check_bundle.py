"""Fail if the built executable contains anything able to use the network.

Usage:  python packaging/check_bundle.py dist/BitwardenExportReader.exe
"""

import sys

from PyInstaller.archive.readers import CArchiveReader

FORBIDDEN = (
    "Qt6Network",
    "QtNetwork",
    "qvnc",
    "qtuiotouch",
    "networkinformation",
    "plugins/tls",
    "QtWebEngine",
)


def main(path: str) -> int:
    names = [name.replace("\\", "/") for name in CArchiveReader(path).toc]
    bad = [n for n in names if any(word in n for word in FORBIDDEN)]
    print(f"{len(names)} files in {path}")
    for name in bad:
        print("NOT ALLOWED:", name)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

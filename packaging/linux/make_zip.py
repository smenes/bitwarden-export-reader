"""Build the Linux .zip: the standalone program, its installer and instructions.

Usage:  python packaging/linux/make_zip.py dist/BitwardenExportReader v1.0.0 release/

Creates release/BitwardenExportReader-v1.0.0-linux-x86_64.zip, holding one
folder with everything needed to install the app without Internet.
"""

from __future__ import annotations

import shutil
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LINUX = ROOT / "packaging" / "linux"

EXECUTABLE = 0o755
REGULAR = 0o644


def _info(name: str, mode: int) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=time.localtime()[:6])
    info.create_system = 3  # Unix, so that unzip keeps the permissions below
    info.external_attr = (0o100000 | mode) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def build(program: Path, version: str, out_dir: Path) -> Path:
    folder = f"BitwardenExportReader-{version}-linux"
    target = out_dir / f"BitwardenExportReader-{version}-linux-x86_64.zip"
    out_dir.mkdir(parents=True, exist_ok=True)

    files = {  # name in the zip: (source, mode)
        "BitwardenExportReader": (program, EXECUTABLE),
        "install.sh": (LINUX / "install-from-zip.sh", EXECUTABLE),
        "bwreader.desktop": (LINUX / "bwreader.desktop", REGULAR),
        "bwreader.svg": (ROOT / "src" / "bwreader" / "assets" / "icon.svg", REGULAR),
        "LISEZMOI.txt": (LINUX / "LISEZMOI.txt", REGULAR),
        "README.txt": (LINUX / "README.txt", REGULAR),
        "README.md": (ROOT / "README.md", REGULAR),
        "README.en.md": (ROOT / "README.en.md", REGULAR),
        # Written by the build next to the program: this app's license and
        # the licenses of everything bundled in it.
        "LICENSES.txt": (program.parent / "LICENSES.txt", REGULAR),
    }
    with zipfile.ZipFile(target, "w") as archive:
        for name, (source, mode) in files.items():
            info = _info(f"{folder}/{name}", mode)
            if source.name in ("LISEZMOI.txt", "README.txt"):
                text = source.read_text(encoding="utf-8").replace("@VERSION@", version)
                archive.writestr(info, text.encode("utf-8"))
            else:
                with source.open("rb") as src, archive.open(info, "w") as dst:
                    shutil.copyfileobj(src, dst)
    return target


if __name__ == "__main__":
    print(build(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])))

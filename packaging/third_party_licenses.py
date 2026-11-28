"""Write LICENSES.txt: the license of this app and of everything bundled with it.

packaging/bwreader.spec calls write_licenses() with the files that PyInstaller
bundles. Each bundled file is attributed to where it comes from:

- a Python package: its own license files (from its .dist-info folder);
- Python itself: its LICENSE.txt, which also covers what Python bundles;
- Qt for Python (PySide6, shiboken6): LGPL-3.0, whose text is in
  packaging/licenses/ (the wheels do not ship it). The ICU library that the
  Linux wheel ships has its own license there too;
- the Microsoft C runtime (Windows): redistributable, mentioned by name;
- any other library, copied from the build system (Linux): the license
  files of the system package that owns it (dpkg or pacman).

If a bundled library cannot be attributed, the build stops: a release never
ships with an incomplete license file.
"""

from __future__ import annotations

import hashlib
import importlib.metadata as metadata
import os
import platform
import re
import shutil
import site
import subprocess  # noqa: S404 (only runs the local package manager)
import sys
import sysconfig
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LICENSE_DIR = ROOT / "packaging" / "licenses"
REPOSITORY = "https://github.com/smenes/bitwarden-export-reader"
OWN_DIRS = [ROOT / "src", ROOT / "packaging", ROOT / "build"]

QT_DISTRIBUTIONS = {"pyside6-essentials", "shiboken6"}
MS_RUNTIME = re.compile(r"^(vcruntime|msvcp|concrt|ucrtbase|api-ms-win-)", re.IGNORECASE)
ICU_LIBRARY = re.compile(r"libicu\w*\.so\.(\d+)")
BINARY_TYPES = {"BINARY", "EXTENSION"}
C_LOCALE = {**os.environ, "LC_ALL": "C"}

QT_NOTE = f"""\
Qt and Qt for Python are used here under the GNU Lesser General Public
License version 3 (they are also available under other licenses). Their
source code is available at https://download.qt.io/official_releases/qt/
and https://download.qt.io/official_releases/QtForPython/ . This app is
open source: you can rebuild it with a modified version of Qt or Qt for
Python by following CONTRIBUTING.md in its source code:
{REPOSITORY}
Qt itself contains third-party code, listed with its licenses at
https://doc.qt.io/qt-6/licenses-used-in-qt.html ."""

MS_NOTE = """\
Microsoft Visual C++ Runtime and Universal C Runtime. Copyright (c)
Microsoft Corporation. These files are redistributed with this program as
permitted by Microsoft's license terms for them (Visual C++ Redistributable
and Windows SDK)."""


@dataclass
class Component:
    title: str
    license: str
    files: list[str] = field(default_factory=list)
    note: str = ""
    texts: list[tuple[str, str]] = field(default_factory=list)  # (label, text)


class LicenseError(Exception):
    pass


# --- helpers ---------------------------------------------------------------
def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def spdx_ids(expression: str) -> list[str]:
    """License identifiers in an SPDX expression, without OR/AND/WITH."""
    words = re.findall(r"[A-Za-z0-9.+-]+", expression)
    return [w for w in words if w not in {"OR", "AND", "WITH", "or", "and", "with"}]


def _under(path: str, folders) -> bool:
    try:
        return any(Path(path).resolve().is_relative_to(Path(f).resolve()) for f in folders)
    except OSError:
        return False


def _site_dirs() -> list[str]:
    dirs = set(site.getsitepackages()) | {site.getusersitepackages()}
    dirs |= {sysconfig.get_paths()["purelib"], sysconfig.get_paths()["platlib"]}
    # On Windows, getsitepackages() also returns Python's own folder: keep only
    # the real package folders.
    return sorted(d for d in dirs if Path(d).name in ("site-packages", "dist-packages"))


def _python_dirs() -> list[str]:
    dirs = {sysconfig.get_paths()["stdlib"], sysconfig.get_paths()["platstdlib"]}
    if sys.platform == "win32" or not sys.base_prefix.startswith("/usr"):
        dirs.add(sys.base_prefix)  # a Python installed in its own folder
    return sorted(dirs)


def _site_top(path: str, site_dirs) -> str | None:
    """First folder (or file) of `path` inside the package folder holding it."""
    for folder in sorted(site_dirs, key=len, reverse=True):  # most specific first
        if _under(path, [folder]):
            return Path(path).resolve().relative_to(Path(folder).resolve()).parts[0]
    return None


def _distribution(top: str, owners) -> str | None:
    if top.endswith(".dist-info"):
        return normalize(top.split("-")[0])
    names = owners.get(top.split(".")[0])
    return normalize(names[0]) if names else None


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _run(*command: str) -> str | None:
    if not shutil.which(command[0]):
        return None
    result = subprocess.run(command, capture_output=True, text=True, env=C_LOCALE, check=False)  # noqa: S603
    return result.stdout if result.returncode == 0 else None


# --- what each origin contributes ------------------------------------------
def python_component() -> Component:
    candidates = [Path(sysconfig.get_paths()["stdlib"]) / "LICENSE.txt"]
    candidates.append(Path(sys.base_prefix) / "LICENSE.txt")
    for path in candidates:
        if path.is_file():
            return Component(
                f"Python {platform.python_version()}",
                "PSF-2.0 (and the licenses of what Python includes, in the same text)",
                texts=[("Python license", _read(path))],
            )
    raise LicenseError("Python's LICENSE.txt was not found")


def package_component(name: str) -> Component:
    dist = metadata.distribution(name)
    meta = dist.metadata
    license_name = meta.get("License-Expression") or (meta.get("License") or "").strip()
    texts = []
    for file in dist.files or []:
        parts = Path(str(file)).parts
        if parts[0].endswith(".dist-info") and (
            "licenses" in parts or re.match(r"(LICEN[CS]E|COPYING|NOTICE)", parts[-1], re.I)
        ):
            texts.append((f"{meta['Name']}: {parts[-1]}", _read(Path(dist.locate_file(file)))))
    if not texts:
        raise LicenseError(f"no license file found for the Python package {name}")
    return Component(f"{meta['Name']} {dist.version}", license_name or "see text", texts=texts)


def qt_component() -> Component:
    versions = ", ".join(
        f"{metadata.distribution(n).metadata['Name']} {metadata.version(n)}"
        for n in sorted(QT_DISTRIBUTIONS)
    )
    return Component(
        f"Qt for Python ({versions}) and the Qt libraries",
        "LGPL-3.0-only",
        note=QT_NOTE,
        texts=[("LGPL-3.0 (includes GPL-3.0)", _read(LICENSE_DIR / "LGPL-3.0-only.txt"))],
    )


def icu_component(major: str) -> Component:
    path = LICENSE_DIR / f"ICU-{major}.txt"
    if not path.is_file():
        raise LicenseError(f"Qt ships ICU {major}: add its LICENSE as {path}")
    return Component(
        f"ICU {major} (shipped with Qt for Python)", "ICU", texts=[(f"ICU {major}", _read(path))]
    )


def _path_variants(path: str) -> list[str]:
    variants = []
    for p in (path, os.path.realpath(path)):
        variants.append(p)
        if p.startswith("/usr/lib/"):
            variants.append(p[len("/usr") :])
        elif p.startswith("/lib/"):
            variants.append("/usr" + p)
    return list(dict.fromkeys(variants))


def _dpkg_package(path: str) -> Component | None:
    for candidate in _path_variants(path):
        out = _run("dpkg-query", "-S", candidate)
        if not out:
            continue
        package = out.splitlines()[0].split(":")[0].strip()
        version = (_run("dpkg-query", "-W", "-f=${Version}", package) or "").strip()
        copyright_file = Path("/usr/share/doc") / package / "copyright"
        if copyright_file.is_file():
            return Component(
                f"{package} {version}".strip(),
                "see the copyright file",
                texts=[(f"{package}: copyright", _read(copyright_file))],
            )
    return None


def _pacman_package(path: str) -> Component | None:
    for candidate in _path_variants(path):
        out = _run("pacman", "-Qqo", candidate)
        if not out:
            continue
        package = out.strip()
        version = (_run("pacman", "-Q", package) or package).strip()
        info = _run("pacman", "-Qi", package) or ""
        match = re.search(r"^Licenses\s*:\s*(.+)$", info, re.MULTILINE)
        expression = match.group(1).strip() if match else ""
        texts = []
        folder = Path("/usr/share/licenses") / package
        if folder.is_dir():
            texts += [
                (f"{package}: {f.name}", _read(f)) for f in sorted(folder.rglob("*")) if f.is_file()
            ]
        for spdx_id in spdx_ids(expression):
            spdx_file = Path("/usr/share/licenses/spdx") / f"{spdx_id}.txt"
            if spdx_file.is_file():
                texts.append((spdx_id, _read(spdx_file)))
        if texts:
            return Component(version, expression or "see text", texts=texts)
    return None


def system_component(path: str) -> Component | None:
    return _dpkg_package(path) or _pacman_package(path)


# --- putting it together ---------------------------------------------------
def collect(toc) -> list[Component]:
    site_dirs, python_dirs = _site_dirs(), _python_dirs()
    owners = metadata.packages_distributions()
    distributions = {"pyinstaller"}  # its bootloader starts the bundled program
    icu_versions: set[str] = set()
    ms_runtime: list[str] = []
    system: dict[str, Component] = {}
    problems: list[str] = []

    for dest, src, kind in toc:
        if kind == "SYMLINK" or not src or not os.path.exists(src):
            continue
        name = Path(dest).name
        # Order matters: site-packages is often inside Python's own folder.
        if MS_RUNTIME.match(name):
            ms_runtime.append(name)
        elif _under(src, OWN_DIRS):
            continue
        elif (top := _site_top(src, site_dirs)) is not None:
            dist = _distribution(top, owners)
            if dist:
                distributions.add(dist)
                if dist in QT_DISTRIBUTIONS and (icu := ICU_LIBRARY.search(name)):
                    icu_versions.add(icu.group(1))
            elif kind in BINARY_TYPES:
                problems.append(f"no Python package owns {src}")
        elif _under(src, python_dirs):
            continue
        elif kind in BINARY_TYPES:
            component = system_component(src)
            if component is None:
                problems.append(f"no license found for the library {src}")
            else:
                system.setdefault(component.title, component).files.append(name)

    components = [python_component()]
    try:
        if distributions & QT_DISTRIBUTIONS:
            components.append(qt_component())
        components += [icu_component(v) for v in sorted(icu_versions)]
        components += [package_component(d) for d in sorted(distributions - QT_DISTRIBUTIONS)]
    except LicenseError as error:
        problems.append(str(error))
    if ms_runtime:
        components.append(
            Component(
                "Microsoft C runtime", "Microsoft redistributable", sorted(ms_runtime), MS_NOTE
            )
        )
    components += [system[k] for k in sorted(system, key=str.lower)]

    if problems:
        raise LicenseError("Cannot write a complete license file:\n  " + "\n  ".join(problems))
    return components


def render(components: list[Component], version: str) -> str:
    rule = "=" * 72
    out = [
        f"Bitwarden Export Reader {version} - licenses",
        rule,
        "",
        "Bitwarden Export Reader is free software under the MIT License (full",
        "text below). This program also contains the software listed after it,",
        "each under its own license. Their full license texts come at the end.",
        "",
        f"Source code: {REPOSITORY}",
        "",
        _read(ROOT / "LICENSE").strip(),
        "",
        rule,
        "BUNDLED SOFTWARE",
        rule,
    ]
    numbers: dict[str, int] = {}  # text digest -> number, so each text appears once
    texts: list[tuple[int, str, str]] = []
    for component in components:
        refs = []
        for label, text in component.texts:
            digest = hashlib.sha256(text.encode()).hexdigest()
            if digest not in numbers:
                numbers[digest] = len(numbers) + 1
                texts.append((numbers[digest], label, text))
            refs.append(f"[{numbers[digest]}]")
        out += ["", f"* {component.title}", f"  License: {component.license}"]
        if component.files:
            out.append("  Files: " + ", ".join(sorted(set(component.files))))
        if component.note:
            out += ["  " + line for line in component.note.splitlines()]
        if refs:
            out.append("  License text: " + " ".join(refs))
    out += ["", rule, "LICENSE TEXTS", rule]
    for number, label, text in texts:
        out += ["", "-" * 72, f"[{number}] {label}", "-" * 72, "", text.strip()]
    return "\n".join(out) + "\n"


def write_licenses(toc, out: Path, version: str) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(collect(toc), version), encoding="utf-8")

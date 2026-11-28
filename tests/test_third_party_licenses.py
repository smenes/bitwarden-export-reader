"""The license file of the built program (packaging/third_party_licenses.py)."""

import sys
from pathlib import Path

import cryptography
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packaging"))
import third_party_licenses as tpl  # noqa: E402

CRYPTOGRAPHY_FILE = str(Path(cryptography.__file__))


def test_spdx_ids():
    assert tpl.spdx_ids("Apache-2.0 OR BSD-3-Clause") == ["Apache-2.0", "BSD-3-Clause"]
    assert tpl.spdx_ids("GPL-3.0-or-later WITH GCC-exception-3.1") == [
        "GPL-3.0-or-later",
        "GCC-exception-3.1",
    ]


def test_bundled_python_packages_and_microsoft_runtime_are_listed():
    toc = [
        ("cryptography/__init__.pyc", CRYPTOGRAPHY_FILE, "PYMODULE"),
        # Recognised by its name; any existing file can stand for it here.
        ("VCRUNTIME140.dll", CRYPTOGRAPHY_FILE, "BINARY"),
        ("bwreader/locales/fr.json", str(tpl.ROOT / "src/bwreader/locales/fr.json"), "DATA"),
    ]
    titles = [c.title for c in tpl.collect(toc)]
    assert titles[0].startswith("Python ")
    assert any(t.startswith("cryptography ") for t in titles)
    assert any(t.startswith("pyinstaller ") for t in titles)  # its bootloader is always bundled
    assert "Microsoft C runtime" in titles


def test_an_unidentified_library_stops_the_build(tmp_path):
    library = tmp_path / "libmystery.so.1"
    library.write_bytes(b"\x7fELF")
    with pytest.raises(tpl.LicenseError, match="libmystery"):
        tpl.collect([("libmystery.so.1", str(library), "BINARY")])


def test_each_license_text_appears_once():
    same = "Same license text"
    components = [
        tpl.Component("one 1.0", "MIT", texts=[("one: LICENSE", same)]),
        tpl.Component("two 2.0", "MIT", texts=[("two: LICENSE", same)]),
    ]
    text = tpl.render(components, "9.9.9")
    assert text.count(same) == 1
    assert text.count("License text: [1]") == 2
    assert text.startswith("Bitwarden Export Reader 9.9.9 - licenses")
    assert "MIT License" in text  # this app's own license comes first


def test_the_most_specific_package_folder_wins(tmp_path):
    # Windows lists both Python's folder and its site-packages folder.
    packages = tmp_path / "Lib" / "site-packages"
    module = packages / "somepackage" / "module.py"
    module.parent.mkdir(parents=True)
    module.write_text("")
    assert tpl._site_top(str(module), [str(tmp_path), str(packages)]) == "somepackage"

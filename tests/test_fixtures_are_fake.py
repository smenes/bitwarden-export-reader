"""Safety net: every export in tests/fixtures/ must contain FAKE data only.

A real vault cannot pass this test: it would not open with the public test
passwords, and its item names would not contain "FAKE".
"""

import json
from pathlib import Path

import pytest

from bwreader import export_file as ef
from fixture_passwords import PASSWORDS

FIXTURES = Path(__file__).parent / "fixtures"

# Synthetic files that are broken on purpose and therefore cannot be opened.
BROKEN_ON_PURPOSE = {
    "tampered.fake.json",
    "newer-format.fake.json",
    "kdf-out-of-range.fake.json",
    "account-restricted.fake.json",
}

EXPORT_SUFFIXES = {".json", ".csv", ".zip"}
ALL_FILES = sorted(p for p in FIXTURES.rglob("*") if p.is_file() and p.suffix in EXPORT_SUFFIXES)


@pytest.mark.parametrize("path", ALL_FILES, ids=lambda p: str(p.relative_to(FIXTURES)))
def test_fixture_contains_only_fake_data(path: Path):
    assert path.name.endswith(".fake.json"), "test exports must be named *.fake.json"
    if path.name in BROKEN_ON_PURPOSE:
        assert path.parent.name == "synthetic"
        return

    export = ef.read_export(path.read_bytes())
    text = ef.decrypt_export(export, PASSWORDS.get(path.name, ""))
    vault = json.loads(text)

    for item in vault["items"]:
        if isinstance(item, dict) and item.get("name") is not None:
            assert "FAKE" in item["name"], f"item without FAKE in its name: {path.name}"
    for group in ("folders", "collections"):
        for entry in vault.get(group) or []:
            assert "FAKE" in entry["name"], f"{group[:-1]} without FAKE in its name: {path.name}"

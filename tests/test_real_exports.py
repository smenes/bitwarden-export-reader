"""Exports made by Bitwarden itself give back exactly what was imported.

The files in tests/fixtures/real/ were created by importing
source/all-types.fake.json into a dedicated TEST Bitwarden account and
exporting it again (see tests/fixtures/README.md). Missing files are skipped.
"""

import json
from pathlib import Path

import pytest

from bwreader import export_file as ef
from bwreader import presenter
from bwreader.vault import parse_vault
from fixture_passwords import PASSWORDS

FIXTURES = Path(__file__).parent / "fixtures"
SOURCE = json.loads((FIXTURES / "source" / "all-types.fake.json").read_text(encoding="utf-8"))
REAL = ["bitwarden-pbkdf2.fake.json", "bitwarden-argon2id.fake.json"]

# Bitwarden gives new ids and dates on import, and links items to folders by id.
CHANGED_BY_IMPORT = {"id", "folderId", "creationDate", "revisionDate", "collectionIds"}
# Item types that Bitwarden may not import yet (still behind a feature flag).
NEWER_TYPES = {6, 7, 8}


def normalize(value):
    """Bitwarden leaves out empty fields: treat absent, null and [] the same."""
    if isinstance(value, dict):
        return {
            k: normalize(v)
            for k, v in value.items()
            if k not in CHANGED_BY_IMPORT and v not in (None, [])
        }
    if isinstance(value, list):
        return [normalize(v) for v in value]
    return value


def open_real(name: str) -> str:
    path = FIXTURES / "real" / name
    if not path.exists():
        pytest.skip(f"{name} not created yet (see tests/fixtures/README.md)")
    return ef.decrypt_export(ef.read_export(path.read_bytes()), PASSWORDS[name])


@pytest.mark.parametrize("name", REAL)
def test_real_export_matches_what_was_imported(name):
    real = json.loads(open_real(name))
    source_items = {item["name"]: item for item in SOURCE["items"]}
    real_items = {item["name"]: item for item in real["items"]}

    missing = {source_items[n]["type"] for n in source_items.keys() - real_items.keys()}
    assert missing <= NEWER_TYPES, "Bitwarden dropped an item of a supported type"
    for item_name, item in real_items.items():
        assert normalize(item) == normalize(source_items[item_name]), item_name


@pytest.mark.parametrize("name", REAL)
def test_real_export_keeps_folders(name):
    real = json.loads(open_real(name))

    def folder_of(doc):
        folders = {f["id"]: f["name"] for f in doc["folders"]}
        return {item["name"]: folders.get(item.get("folderId")) for item in doc["items"]}

    expected = folder_of(SOURCE)
    assert all(expected[n] == folder for n, folder in folder_of(real).items())


@pytest.mark.parametrize("name", REAL)
def test_every_real_item_can_be_shown(name):
    vault = parse_vault(open_real(name))
    assert vault.items
    for item in vault.items:
        view = presenter.present(item, vault)
        assert view.title.startswith("FAKE")

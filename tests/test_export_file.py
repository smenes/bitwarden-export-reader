"""Tests for bwreader.export_file: recognising files and every error message case."""

import json
from pathlib import Path

import pytest

from bwreader import export_file as ef
from fixture_passwords import PASSWORDS

FIXTURES = Path(__file__).parent / "fixtures"
SOURCE = FIXTURES / "source" / "all-types.fake.json"
SYNTHETIC = FIXTURES / "synthetic"


def open_fixture(name: str, password: str | None = None) -> str:
    export = ef.read_export((SYNTHETIC / name).read_bytes())
    return ef.decrypt_export(export, PASSWORDS[name] if password is None else password)


@pytest.mark.parametrize("name", ["pbkdf2.fake.json", "argon2id.fake.json"])
def test_decrypts_to_exact_source_text(name):
    assert open_fixture(name) == SOURCE.read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["pbkdf2.fake.json", "argon2id.fake.json"])
def test_wrong_password(name):
    with pytest.raises(ef.WrongPasswordError):
        open_fixture(name, "not the password")


@pytest.mark.parametrize("password", ["", "   "])
def test_empty_password_is_wrong_password(password):
    with pytest.raises(ef.WrongPasswordError):
        open_fixture("pbkdf2.fake.json", password)


def test_unencrypted_export_opens_without_password():
    raw = SOURCE.read_bytes()
    export = ef.read_export(raw)
    assert export.kind == ef.KIND_UNENCRYPTED
    assert not export.needs_password
    assert ef.decrypt_export(export, "") == raw.decode("utf-8")


def test_unencrypted_export_with_utf8_bom():
    export = ef.read_export(b"\xef\xbb\xbf" + SOURCE.read_bytes())
    assert export.kind == ef.KIND_UNENCRYPTED


def test_password_protected_is_recognised():
    export = ef.read_export((SYNTHETIC / "pbkdf2.fake.json").read_bytes())
    assert export.needs_password


@pytest.mark.parametrize(
    "name, error",
    [
        ("tampered.fake.json", ef.CorruptedError),
    ],
)
def test_errors_after_password(name, error):
    with pytest.raises(error):
        open_fixture(name)


@pytest.mark.parametrize(
    "name, error",
    [
        ("account-restricted.fake.json", ef.AccountRestrictedError),
        ("newer-format.fake.json", ef.NewerFormatError),
        ("kdf-out-of-range.fake.json", ef.UnsupportedSettingsError),
    ],
)
def test_errors_before_password(name, error):
    with pytest.raises(error):
        ef.read_export((SYNTHETIC / name).read_bytes())


@pytest.mark.parametrize(
    "raw, error",
    [
        (b"", ef.NotAnExportError),
        (b"name,login_username\nFAKE,fake\n", ef.NotAnExportError),  # CSV export
        (b"PK\x03\x04FAKE zip", ef.ZipExportError),
        (b"\xff\xfe\x00garbage", ef.NotAnExportError),
        (b"[1, 2, 3]", ef.NotAnExportError),
        (b'{"hello": "world"}', ef.NotAnExportError),
        (b'{"encrypted": false}', ef.NotAnExportError),
        (b"[" * 100_000, ef.NotAnExportError),
    ],
)
def test_unrecognised_files(raw, error):
    with pytest.raises(error):
        ef.read_export(raw)


def test_too_large(monkeypatch):
    monkeypatch.setattr(ef, "MAX_FILE_SIZE", 10)
    with pytest.raises(ef.TooLargeError):
        ef.read_export(b'{"items": [], "x": 1}')


@pytest.mark.parametrize("missing", ["salt", "encKeyValidation_DO_NOT_EDIT", "data"])
def test_missing_fields(missing):
    doc = json.loads((SYNTHETIC / "pbkdf2.fake.json").read_text(encoding="utf-8"))
    del doc[missing]
    with pytest.raises(ef.UnsupportedSettingsError):
        ef.read_export(json.dumps(doc).encode())


def test_memory_error_is_reported(monkeypatch):
    def boom(*args, **kwargs):
        raise MemoryError

    monkeypatch.setattr(ef.crypto, "derive_kdf_key", boom)
    with pytest.raises(ef.OutOfMemoryError):
        open_fixture("argon2id.fake.json")


def test_errors_never_contain_content():
    with pytest.raises(ef.ExportError) as info:
        open_fixture("pbkdf2.fake.json", "FAKE-secret-guess")
    assert "FAKE" not in str(info.value)
    assert str(info.value) == info.value.code

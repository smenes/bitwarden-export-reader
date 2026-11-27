"""Recognise a Bitwarden JSON export and turn it into readable JSON text.

File formats come from bitwarden/clients @ e3d37ad4,
libs/tools/export-vault-core/src/types/bitwarden-json-export-types.ts:

  unencrypted        {"encrypted": false, "items": [...], "folders"|"collections": [...]}
  account-restricted {"encrypted": true, "encKeyValidation_DO_NOT_EDIT": ..., "items": [...]}
  password-protected {"encrypted": true, "passwordProtected": true, "salt": ...,
                      "kdfType": ..., "kdfIterations": ..., ["kdfMemory", "kdfParallelism"],
                      "encKeyValidation_DO_NOT_EDIT": "2...", "data": "2..."}

Each error has a `code`; the interface turns it into a translated message
("error.<code>" in the locale files). Errors never contain file content.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from . import crypto

MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB: far above any real vault export.

KIND_PASSWORD_PROTECTED = "password_protected"  # noqa: S105 (a label, not a password)
KIND_UNENCRYPTED = "unencrypted"


class ExportError(Exception):
    """A problem the user can understand. `code` selects the message."""

    code = "unexpected"

    def __init__(self) -> None:
        super().__init__(self.code)


class TooLargeError(ExportError):
    code = "too_large"


class NotAnExportError(ExportError):
    code = "not_an_export"


class ZipExportError(ExportError):
    code = "zip_export"


class AccountRestrictedError(ExportError):
    code = "account_restricted"


class UnsupportedSettingsError(ExportError):
    code = "unsupported_settings"


class NewerFormatError(ExportError):
    code = "newer_format"


class WrongPasswordError(ExportError):
    code = "wrong_password"


class CorruptedError(ExportError):
    code = "corrupted"


class OutOfMemoryError(ExportError):
    code = "out_of_memory"


@dataclass(frozen=True)
class ExportFile:
    """A recognised export, not yet decrypted."""

    kind: str
    document: dict
    text: str  # the file's text; only meaningful for unencrypted exports

    @property
    def needs_password(self) -> bool:
        return self.kind == KIND_PASSWORD_PROTECTED


def read_export(raw: bytes) -> ExportFile:
    """Recognise the file. Raises an ExportError if it cannot be opened."""
    if len(raw) > MAX_FILE_SIZE:
        raise TooLargeError()
    if raw.startswith(b"PK\x03\x04"):
        raise ZipExportError()

    try:
        text = raw.decode("utf-8-sig")
        document = json.loads(text)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise NotAnExportError() from None

    if not isinstance(document, dict):
        raise NotAnExportError()

    if document.get("encrypted") is True:
        if document.get("passwordProtected") is True:
            _check_password_protected(document)
            return ExportFile(KIND_PASSWORD_PROTECTED, document, "")
        raise AccountRestrictedError()

    if isinstance(document.get("items"), list):
        return ExportFile(KIND_UNENCRYPTED, document, text)

    raise NotAnExportError()


def _check_password_protected(document: dict) -> None:
    """Validate everything we can before asking for the password."""
    for key in ("salt", "encKeyValidation_DO_NOT_EDIT", "data"):
        value = document.get(key)
        if not isinstance(value, str) or not value:
            raise UnsupportedSettingsError()

    for key in ("encKeyValidation_DO_NOT_EDIT", "data"):
        enc_type = crypto.EncString.encrypted_type(document[key])
        if enc_type is None:
            raise UnsupportedSettingsError()
        if enc_type != crypto.ENC_TYPE_AES256_CBC_HMAC_SHA256:
            raise NewerFormatError()

    try:
        crypto.KdfParams.from_export(document)
    except crypto.UnsupportedKdfError:
        raise UnsupportedSettingsError() from None


def decrypt_export(export: ExportFile, password: str) -> str:
    """Return the export as readable JSON text (exactly what Bitwarden wrote).

    For an unencrypted export the password is ignored and the text is
    returned as is.
    """
    if export.kind == KIND_UNENCRYPTED:
        return export.text

    document = export.document
    # Bitwarden rejects an empty or whitespace-only password the same way.
    if not password or password.isspace():
        raise WrongPasswordError()

    try:
        params = crypto.KdfParams.from_export(document)
        enc_key, mac_key = crypto.derive_export_keys(password, document["salt"], params)
    except crypto.UnsupportedKdfError:
        raise UnsupportedSettingsError() from None
    except MemoryError:
        raise OutOfMemoryError() from None

    # 1) The validation value tells us whether the password is right.
    try:
        crypto.decrypt(document["encKeyValidation_DO_NOT_EDIT"], enc_key, mac_key)
    except crypto.IntegrityError:
        raise WrongPasswordError() from None
    except crypto.UnsupportedEncryptionError:
        raise NewerFormatError() from None
    except crypto.CryptoError:
        raise CorruptedError() from None

    # 2) The password is right: any problem now means a damaged file.
    try:
        plain = crypto.decrypt(document["data"], enc_key, mac_key)
        text = plain.decode("utf-8")
        content = json.loads(text)
    except crypto.UnsupportedEncryptionError:
        raise NewerFormatError() from None
    except (crypto.CryptoError, UnicodeDecodeError, ValueError, RecursionError):
        raise CorruptedError() from None

    if not isinstance(content, dict) or not isinstance(content.get("items"), list):
        raise CorruptedError()
    return text

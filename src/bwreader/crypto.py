"""Cryptography for Bitwarden "password protected" exports.

Nothing here comes from memory: every step follows Bitwarden's own source code.

bitwarden/clients @ e3d37ad43e1cbf3780728890f9979436b380b21a
  - libs/tools/export-vault-core/src/services/base-vault-export.service.ts
      buildPasswordExport(): the account's KDF settings, a random salt,
      deriveVaultExportKey(), then encrypts a GUID (validation) and the data.
  - libs/legacy-crypto/src/services/default-key-generation.service.ts
      deriveVaultExportKey() = stretchKey(deriveKeyFromPassword()).
      The password AND the salt string are UTF-8 encoded (the base64 salt is
      NOT decoded).
  - libs/importer/src/importers/bitwarden/password-protected-kdf-config.ts
      Accepted bounds for KDF parameters in an import file.

bitwarden/sdk-internal @ 3dd0ef5c866cae13775848e3fde58720d6ad16ec
  - crates/bitwarden-crypto/src/keys/kdf.rs
      PBKDF2-HMAC-SHA256 -> 32 bytes.
      Argon2id v0x13 -> 32 bytes, salt = SHA-256(salt), memory in MiB * 1024 KiB.
  - crates/bitwarden-crypto/src/keys/utils.rs
      stretch_key(): HKDF-Expand (no Extract) with info "enc" and "mac".
  - crates/bitwarden-crypto/src/enc_string/symmetric.rs
      "2.<iv>|<data>|<mac>" (AES-256-CBC + HMAC-SHA256), all base64.
  - crates/bitwarden-crypto/src/hazmat/symmetric_encryption/aes256_cbc_hmac_sha256_ae.rs
      MAC = HMAC-SHA256(mac_key, iv || data), checked before decrypting.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
from dataclasses import dataclass

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

KDF_PBKDF2_SHA256 = 0
KDF_ARGON2ID = 1

# Bounds from password-protected-kdf-config.ts (import side) and kdf-config.ts.
# They protect against a booby-trapped file asking for absurd amounts of work
# or memory before we even know whether the password is right.
PBKDF2_ITERATIONS = (5_000, 2_000_000)
ARGON2_ITERATIONS = (2, 10)
ARGON2_MEMORY_MIB = (16, 1024)
ARGON2_PARALLELISM = (1, 16)

# The only EncString type used by password-protected exports today.
ENC_TYPE_AES256_CBC_HMAC_SHA256 = "2"


class CryptoError(Exception):
    """Base class for every problem in this module. Never carries secrets."""


class UnsupportedKdfError(CryptoError):
    """Unknown KDF, or parameters outside the range Bitwarden produces."""


class UnsupportedEncryptionError(CryptoError):
    """A well-formed EncString of a type other than 2 (e.g. a future format)."""


class MalformedError(CryptoError):
    """The encrypted text is not a valid EncString, or padding is invalid."""


class IntegrityError(CryptoError):
    """The MAC does not match: wrong key (password) or modified data."""


def _int_in_range(value: object, bounds: tuple[int, int]) -> bool:
    # bool is a subclass of int in Python; JSON true/false must not count.
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and bounds[0] <= value <= bounds[1]
    )


@dataclass(frozen=True)
class KdfParams:
    """Key derivation settings stored in the export file."""

    kdf_type: int
    iterations: int
    memory_mib: int | None = None
    parallelism: int | None = None

    @classmethod
    def from_export(cls, doc: dict) -> KdfParams:
        """Read and validate the KDF settings of a password-protected export."""
        kdf_type = doc.get("kdfType")
        iterations = doc.get("kdfIterations")

        if kdf_type == KDF_PBKDF2_SHA256 and not isinstance(kdf_type, bool):
            if _int_in_range(iterations, PBKDF2_ITERATIONS):
                return cls(KDF_PBKDF2_SHA256, iterations)
            raise UnsupportedKdfError("PBKDF2 parameters out of range")

        if kdf_type == KDF_ARGON2ID and not isinstance(kdf_type, bool):
            memory = doc.get("kdfMemory")
            parallelism = doc.get("kdfParallelism")
            if (
                _int_in_range(iterations, ARGON2_ITERATIONS)
                and _int_in_range(memory, ARGON2_MEMORY_MIB)
                and _int_in_range(parallelism, ARGON2_PARALLELISM)
            ):
                return cls(KDF_ARGON2ID, iterations, memory, parallelism)
            raise UnsupportedKdfError("Argon2id parameters out of range")

        raise UnsupportedKdfError("Unknown KDF type")


def derive_kdf_key(password: bytes, salt: bytes, params: KdfParams) -> bytes:
    """Return the 32-byte key derived from the password (before stretching)."""
    if params.kdf_type == KDF_PBKDF2_SHA256:
        return hashlib.pbkdf2_hmac("sha256", password, salt, params.iterations, dklen=32)

    if params.kdf_type == KDF_ARGON2ID:
        # Bitwarden hashes the salt with SHA-256 before giving it to Argon2id.
        argon = Argon2id(
            salt=hashlib.sha256(salt).digest(),
            length=32,
            iterations=params.iterations,
            lanes=params.parallelism,
            memory_cost=params.memory_mib * 1024,  # MiB -> KiB
        )
        return argon.derive(password)

    raise UnsupportedKdfError("Unknown KDF type")


def _hkdf_expand_32(prk: bytes, info: bytes) -> bytes:
    """HKDF-Expand (RFC 5869) with SHA-256 for a 32-byte output.

    32 bytes is exactly one SHA-256 block, so the output is T(1) =
    HMAC(prk, info || 0x01).
    """
    return hmac.new(prk, info + b"\x01", hashlib.sha256).digest()


def stretch_key(key: bytes) -> tuple[bytes, bytes]:
    """Split a 32-byte KDF key into (encryption key, MAC key), like Bitwarden."""
    if len(key) != 32:
        raise ValueError("stretch_key expects 32 bytes")
    return _hkdf_expand_32(key, b"enc"), _hkdf_expand_32(key, b"mac")


def derive_export_keys(password: str, salt: str, params: KdfParams) -> tuple[bytes, bytes]:
    """Password + salt from the file -> (encryption key, MAC key)."""
    # Both strings are encoded as UTF-8, exactly like JavaScript's TextEncoder.
    kdf_key = derive_kdf_key(password.encode("utf-8"), salt.encode("utf-8"), params)
    return stretch_key(kdf_key)


@dataclass(frozen=True)
class EncString:
    """A parsed type-2 EncString: "2.<iv>|<data>|<mac>"."""

    iv: bytes
    data: bytes
    mac: bytes

    @classmethod
    def parse(cls, text: object) -> EncString:
        if not isinstance(text, str) or "." not in text:
            raise MalformedError("Not an EncString")

        enc_type, _, rest = text.partition(".")
        if not enc_type.isdigit():
            raise MalformedError("Not an EncString")
        if enc_type != ENC_TYPE_AES256_CBC_HMAC_SHA256:
            raise UnsupportedEncryptionError("Unsupported EncString type")

        parts = rest.split("|")
        if len(parts) != 3:
            raise MalformedError("Wrong number of parts")
        try:
            iv, data, mac = (base64.b64decode(p, validate=True) for p in parts)
        except (binascii.Error, ValueError) as exc:
            raise MalformedError("Invalid base64") from exc

        if len(iv) != 16 or len(mac) != 32 or not data or len(data) % 16:
            raise MalformedError("Invalid lengths")
        return cls(iv, data, mac)

    @staticmethod
    def encrypted_type(text: object) -> str | None:
        """Return the type prefix ("2", "7"...) without parsing the rest."""
        if isinstance(text, str) and "." in text:
            prefix = text.partition(".")[0]
            if prefix.isdigit():
                return prefix
        return None


def decrypt(enc_string: str, enc_key: bytes, mac_key: bytes) -> bytes:
    """Check the MAC, then decrypt an EncString. Returns the plaintext bytes."""
    parsed = EncString.parse(enc_string)

    expected_mac = hmac.new(mac_key, parsed.iv + parsed.data, hashlib.sha256).digest()
    if not hmac.compare_digest(expected_mac, parsed.mac):
        raise IntegrityError("MAC mismatch")

    decryptor = Cipher(algorithms.AES(enc_key), modes.CBC(parsed.iv)).decryptor()
    padded = decryptor.update(parsed.data) + decryptor.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    try:
        return unpadder.update(padded) + unpadder.finalize()
    except ValueError as exc:
        raise MalformedError("Invalid padding") from exc

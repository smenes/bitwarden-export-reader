"""Tests for bwreader.crypto, including Bitwarden's own published test vectors."""

import base64

import pytest

from bwreader import crypto

# Official vectors from bitwarden/sdk-internal @ 3dd0ef5c,
# crates/bitwarden-crypto/src/keys/kdf.rs and keys/utils.rs (unit tests).
SDK_PASSWORD = b"67t9b5g67$%Dh89n"
SDK_SALT = b"test_key"
SDK_PBKDF2_10000 = bytes([
    31, 79, 104, 226, 150, 71, 177, 90, 194, 80, 172, 209, 17, 129, 132, 81,
    138, 167, 69, 167, 254, 149, 2, 27, 39, 197, 64, 42, 22, 195, 86, 75,
])
SDK_ARGON2_4_32_2 = bytes([
    207, 240, 225, 177, 162, 19, 163, 76, 98, 106, 179, 175, 224, 9, 17, 240,
    20, 147, 237, 47, 246, 150, 141, 184, 62, 225, 131, 242, 51, 53, 225, 242,
])
SDK_STRETCHED_ENC = bytes([
    111, 31, 178, 45, 238, 152, 37, 114, 143, 215, 124, 83, 135, 173, 195, 23,
    142, 134, 120, 249, 61, 132, 163, 182, 113, 197, 189, 204, 188, 21, 237, 96,
])
SDK_STRETCHED_MAC = bytes([
    221, 127, 206, 234, 101, 27, 202, 38, 86, 52, 34, 28, 78, 28, 185, 16,
    48, 61, 127, 166, 209, 247, 194, 87, 232, 26, 48, 85, 193, 249, 179, 155,
])


def test_pbkdf2_matches_bitwarden_sdk():
    params = crypto.KdfParams(crypto.KDF_PBKDF2_SHA256, 10_000)
    assert crypto.derive_kdf_key(SDK_PASSWORD, SDK_SALT, params) == SDK_PBKDF2_10000


def test_argon2id_matches_bitwarden_sdk():
    params = crypto.KdfParams(crypto.KDF_ARGON2ID, 4, memory_mib=32, parallelism=2)
    assert crypto.derive_kdf_key(SDK_PASSWORD, SDK_SALT, params) == SDK_ARGON2_4_32_2


def test_stretch_matches_bitwarden_sdk():
    enc, mac = crypto.stretch_key(SDK_PBKDF2_10000)
    assert enc == SDK_STRETCHED_ENC
    assert mac == SDK_STRETCHED_MAC


@pytest.mark.parametrize(
    "doc",
    [
        {"kdfType": 0, "kdfIterations": 4_999},
        {"kdfType": 0, "kdfIterations": 2_000_001},
        {"kdfType": 0, "kdfIterations": "600000"},
        {"kdfType": 0, "kdfIterations": True},
        {"kdfType": 0},
        {"kdfType": 1, "kdfIterations": 1, "kdfMemory": 16, "kdfParallelism": 1},
        {"kdfType": 1, "kdfIterations": 2, "kdfMemory": 15, "kdfParallelism": 1},
        {"kdfType": 1, "kdfIterations": 2, "kdfMemory": 1025, "kdfParallelism": 1},
        {"kdfType": 1, "kdfIterations": 2, "kdfMemory": 16, "kdfParallelism": 17},
        {"kdfType": 1, "kdfIterations": 2, "kdfMemory": 16},
        {"kdfType": 2, "kdfIterations": 600_000},
        {"kdfType": False, "kdfIterations": 600_000},
        {},
    ],
)
def test_kdf_params_rejects_out_of_bounds(doc):
    with pytest.raises(crypto.UnsupportedKdfError):
        crypto.KdfParams.from_export(doc)


def test_kdf_params_accepts_bitwarden_defaults():
    pbkdf2 = crypto.KdfParams.from_export({"kdfType": 0, "kdfIterations": 600_000})
    assert pbkdf2 == crypto.KdfParams(0, 600_000)
    argon = crypto.KdfParams.from_export(
        {"kdfType": 1, "kdfIterations": 6, "kdfMemory": 32, "kdfParallelism": 4}
    )
    assert argon == crypto.KdfParams(1, 6, 32, 4)


def _b64(n: int) -> str:
    return base64.b64encode(bytes(n)).decode()


@pytest.mark.parametrize(
    "text, error",
    [
        (None, crypto.MalformedError),
        ("", crypto.MalformedError),
        ("hello", crypto.MalformedError),
        ("x.abc|def|ghi", crypto.MalformedError),
        ("7.abcdef", crypto.UnsupportedEncryptionError),
        ("0.abc|def", crypto.UnsupportedEncryptionError),
        (f"2.{_b64(16)}|{_b64(16)}", crypto.MalformedError),
        (f"2.{_b64(15)}|{_b64(16)}|{_b64(32)}", crypto.MalformedError),
        (f"2.{_b64(16)}|{_b64(15)}|{_b64(32)}", crypto.MalformedError),
        (f"2.{_b64(16)}|{_b64(16)}|{_b64(31)}", crypto.MalformedError),
        (f"2.{_b64(16)}|!!!!|{_b64(32)}", crypto.MalformedError),
    ],
)
def test_encstring_parse_errors(text, error):
    with pytest.raises(error):
        crypto.EncString.parse(text)


def test_decrypt_detects_wrong_key():
    enc = f"2.{_b64(16)}|{_b64(16)}|{_b64(32)}"
    with pytest.raises(crypto.IntegrityError):
        crypto.decrypt(enc, bytes(32), bytes(32))

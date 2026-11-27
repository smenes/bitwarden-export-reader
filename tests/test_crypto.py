"""Tests for bwreader.crypto, including Bitwarden's own published test vectors."""

import base64

import pytest

from bwreader import crypto

# Official vectors from bitwarden/sdk-internal @ 3dd0ef5c,
# crates/bitwarden-crypto/src/keys/kdf.rs and keys/utils.rs (unit tests),
# written there as decimal byte lists, here in hexadecimal.
SDK_PASSWORD = b"67t9b5g67$%Dh89n"
SDK_SALT = b"test_key"
SDK_PBKDF2_10000 = bytes.fromhex("1f4f68e29647b15ac250acd1118184518aa745a7fe95021b27c5402a16c3564b")
SDK_ARGON2_4_32_2 = bytes.fromhex(
    "cff0e1b1a213a34c626ab3afe00911f01493ed2ff6968db83ee183f23335e1f2"
)
SDK_STRETCHED_ENC = bytes.fromhex(
    "6f1fb22dee9825728fd77c5387adc3178e8678f93d84a3b671c5bdccbc15ed60"
)
SDK_STRETCHED_MAC = bytes.fromhex(
    "dd7fceea651bca265634221c4e1cb910303d7fa6d1f7c257e81a3055c1f9b39b"
)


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

"""TOTP codes, checked against RFC 6238 and Bitwarden's own test vectors."""

import base64
from datetime import UTC, datetime

import pytest

from bwreader import totp

BITWARDEN_TIME = datetime(2023, 1, 1, tzinfo=UTC).timestamp()


# Vectors from bitwarden/sdk-internal @ 3dd0ef5c, crates/bitwarden-vault/src/totp.rs (tests).
@pytest.mark.parametrize(
    "key, code",
    [
        ("WQIQ25BRKZYCJVYP", "194506"),
        ("wqiq25brkzycjvyp", "194506"),
        ("PIUDISEQYA", "829846"),
        ("PIUDISEQYA======", "829846"),
        ("PIUD1IS!EQYA=", "829846"),
        ("ddfdf", "932653"),
        ("HJSGFJHDFDJDJKSDFD", "000034"),
        ("xvdsfasdfasdasdghsgsdfg", "403786"),
        ("KAKFJWOSFJ12NWL", "093430"),
        ("otpauth://totp/test-account?secret=WQIQ25BRKZYCJVYP", "194506"),
        ("OTPauth://totp/test-account?secret=WQIQ25BRKZYCJVYP", "194506"),
        ("otpauth://totp/?secret=WQIQ25BRKZYCJVYP", "194506"),
        ("otpauth://totp/test-account?secret=WQIQ25BRKZYCJVYP&period=60", "730364"),
        ("otpauth://totp/test-account?secret=WQIQ25BRKZYCJVYP&algorithm=SHA256", "842615"),
        ("steam://HXDMVJECJJWSRB3HWIZR4IFUGFTMXBOZ", "7W6CJ"),
        ("StEam://HXDMVJECJJWSRB3HWIZR4IFUGFTMXBOZ", "7W6CJ"),
        ("steam://ABCD123", "N26DF"),
    ],
)
def test_bitwarden_vectors(key, code):
    params = totp.parse(key)
    assert totp.code_at(params, BITWARDEN_TIME) == code


# RFC 6238, Appendix B (8 digits).
RFC_SECRETS = {
    "sha1": b"12345678901234567890",
    "sha256": b"12345678901234567890123456789012",
    "sha512": b"1234567890123456789012345678901234567890123456789012345678901234",
}


@pytest.mark.parametrize(
    "timestamp, algorithm, code",
    [
        (59, "sha1", "94287082"),
        (59, "sha256", "46119246"),
        (59, "sha512", "90693936"),
        (1111111109, "sha1", "07081804"),
        (1234567890, "sha256", "91819424"),
        (20000000000, "sha512", "47863826"),
    ],
)
def test_rfc6238_vectors(timestamp, algorithm, code):
    secret = base64.b32encode(RFC_SECRETS[algorithm]).decode()
    key = f"otpauth://totp/x?secret={secret}&algorithm={algorithm.upper()}&digits=8"
    assert totp.code_at(totp.parse(key), timestamp) == code


@pytest.mark.parametrize("key", [None, "", "   ", "otpauth://totp/x?issuer=y", "!!!!", "1"])
def test_no_usable_secret(key):
    assert totp.parse(key) is None


def test_seconds_remaining():
    params = totp.parse("JBSWY3DPEHPK3PXP")
    _, remaining = totp.current_code(params, now=60 + 10)
    assert remaining == 20

"""Two-step verification codes (TOTP), computed offline like Bitwarden does.

Follows bitwarden/sdk-internal @ 3dd0ef5c, crates/bitwarden-vault/src/totp.rs:
  - the whole key is lower-cased first;
  - "otpauth://..." URIs: secret, algorithm (sha1/sha256/sha512),
    digits (clamped to 0..10) and period (at least 1) from the query;
  - "steam://SECRET": Steam Guard, 5 characters from a special alphabet;
  - anything else: a base32 secret, SHA-1, 6 digits, 30 seconds;
  - base32 decoding ignores invalid characters (Bitwarden's lenient decoder).
"""

from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

BASE32_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
STEAM_CHARS = "23456789BCDFGHJKMNPQRTVWXY"
ALGORITHMS = {"sha1": hashlib.sha1, "sha256": hashlib.sha256, "sha512": hashlib.sha512}


@dataclass(frozen=True)
class TotpParams:
    secret: bytes
    algorithm: str = "sha1"
    digits: int = 6
    period: int = 30
    steam: bool = False


def decode_b32(text: str) -> bytes:
    """Bitwarden's lenient base32: skip unknown characters, drop leftover bits."""
    bits = "".join(f"{BASE32_CHARS.index(c):05b}" for c in text.upper() if c in BASE32_CHARS)
    return bytes(int(bits[i : i + 8], 2) for i in range(0, len(bits) - len(bits) % 8, 8))


def _int(values: dict, name: str) -> int | None:
    try:
        return int(values[name][0])
    except (KeyError, IndexError, ValueError):
        return None


def parse(key: str) -> TotpParams | None:
    """Read a TOTP key as stored in Bitwarden. None if there is no usable secret."""
    if not isinstance(key, str) or not key.strip():
        return None
    key = key.strip().lower()

    if key.startswith("otpauth://"):
        query = parse_qs(urlsplit(key).query)
        if "secret" not in query:
            return None
        digits = _int(query, "digits")
        period = _int(query, "period")
        algorithm = query.get("algorithm", ["sha1"])[0]
        params = TotpParams(
            secret=decode_b32(query["secret"][0]),
            algorithm=algorithm if algorithm in ALGORITHMS else "sha1",
            digits=6 if digits is None else min(max(digits, 0), 10),
            period=30 if period is None else max(period, 1),
        )
    elif key.startswith("steam://"):
        params = TotpParams(secret=decode_b32(key[len("steam://") :]), digits=5, steam=True)
    else:
        params = TotpParams(secret=decode_b32(key))

    return params if params.secret else None


def code_at(params: TotpParams, timestamp: float) -> str:
    counter = int(timestamp) // params.period
    digest = hmac.new(
        params.secret, counter.to_bytes(8, "big"), ALGORITHMS[params.algorithm]
    ).digest()
    offset = digest[-1] & 15
    binary = int.from_bytes(digest[offset : offset + 4], "big") & 0x7FFFFFFF

    if params.steam:
        chars = []
        for _ in range(params.digits):
            chars.append(STEAM_CHARS[binary % len(STEAM_CHARS)])
            binary //= len(STEAM_CHARS)
        return "".join(chars)
    return str(binary % 10**params.digits).zfill(params.digits)


def current_code(params: TotpParams, now: float | None = None) -> tuple[str, int]:
    """(code, seconds before it changes). Depends on this computer's clock."""
    now = time.time() if now is None else now
    return code_at(params, now), params.period - int(now) % params.period

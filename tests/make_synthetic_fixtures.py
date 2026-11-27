"""Generate the synthetic test fixtures in tests/fixtures/synthetic/.

TEST ONLY. This contains an *encryptor* that mirrors Bitwarden's
buildPasswordExport(), so that we can produce edge cases that a real
Bitwarden client would never write (unknown types, tampered data...).
Real interoperability is checked with files exported by Bitwarden itself
(tests/fixtures/real/).

Usage:  python tests/make_synthetic_fixtures.py
Output is deterministic, so re-running it does not change committed files.
"""

from __future__ import annotations

import base64
import copy
import hashlib
import hmac
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))

from bwreader import crypto  # noqa: E402
from fixture_passwords import PASSWORDS  # noqa: E402

SOURCE = ROOT / "fixtures" / "source" / "all-types.fake.json"
OUT = ROOT / "fixtures" / "synthetic"

PBKDF2 = {"kdfType": 0, "kdfIterations": 5000}
ARGON2 = {"kdfType": 1, "kdfIterations": 2, "kdfMemory": 16, "kdfParallelism": 1}


def _det_bytes(label: str, n: int) -> bytes:
    """Deterministic 'random' bytes, so the files are reproducible."""
    return hashlib.sha256(label.encode()).digest()[:n]


def encrypt(plain: bytes, enc_key: bytes, mac_key: bytes, iv: bytes) -> str:
    padder = padding.PKCS7(128).padder()
    padded = padder.update(plain) + padder.finalize()
    enc = Cipher(algorithms.AES(enc_key), modes.CBC(iv)).encryptor()
    data = enc.update(padded) + enc.finalize()
    mac = hmac.new(mac_key, iv + data, hashlib.sha256).digest()
    b64 = base64.b64encode
    return f"2.{b64(iv).decode()}|{b64(data).decode()}|{b64(mac).decode()}"


def password_protect(clear_text: str, password: str, kdf: dict, label: str) -> dict:
    salt = base64.b64encode(_det_bytes(label + "salt", 16)).decode()
    params = crypto.KdfParams.from_export(kdf)
    enc_key, mac_key = crypto.derive_export_keys(password, salt, params)
    validation = "FAKE0000-0000-4000-8000-000000000000"  # Bitwarden uses a random GUID
    doc = {"encrypted": True, "passwordProtected": True, "salt": salt}
    doc.update(kdf)
    doc["encKeyValidation_DO_NOT_EDIT"] = encrypt(
        validation.encode(), enc_key, mac_key, _det_bytes(label + "iv1", 16)
    )
    doc["data"] = encrypt(clear_text.encode(), enc_key, mac_key, _det_bytes(label + "iv2", 16))
    return doc


def dumps(doc: dict) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=2)


def unknown_things(source: dict) -> dict:
    """A vault using things a future Bitwarden version might add."""
    doc = copy.deepcopy(source)
    doc["futureTopLevelKey"] = {"FAKE": True}
    login = doc["items"][0]
    login["futureItemField"] = "FAKE valeur future"
    login["login"]["futureLoginField"] = {"nested": ["FAKE a", "FAKE b"]}
    login["login"]["uris"].append({"match": 9, "uri": "https://future.example.com"})
    login["fields"].append({"name": "FAKE champ futur", "value": "x", "type": 7, "linkedId": None})
    doc["items"].append(
        {
            "id": "1a2b3c4d-0000-4000-8000-000000000099",
            "folderId": None,
            "type": 99,
            "name": "<b>FAKE type futur</b>",
            "notes": None,
            "favorite": False,
            "hoverboard": {
                "model": "FAKE-Hover 3000",
                "secretKey": "FAKE-SECRET-should-be-masked",
                "wheels": 0,
                "colors": ["FAKE rouge", "FAKE bleu"],
            },
        }
    )
    doc["items"].append({"type": 1, "name": None, "login": "not-an-object"})
    doc["items"].append("FAKE not an object at all")
    return doc


def org_export(source: dict) -> dict:
    """Same items, organization-style: collections instead of folders."""
    org_id = "0a0a0a0a-0000-4000-8000-000000000001"
    cols = [
        {
            "id": "c0000000-0000-4000-8000-000000000001",
            "organizationId": org_id,
            "name": "FAKE Collection famille",
            "externalId": None,
        },
        {
            "id": "c0000000-0000-4000-8000-000000000002",
            "organizationId": org_id,
            "name": "FAKE Collection travail",
            "externalId": "FAKE-EXT-1",
        },
    ]
    items = []
    for i, item in enumerate(copy.deepcopy(source["items"])):
        item["organizationId"] = org_id
        item["folderId"] = None
        item["collectionIds"] = [cols[i % 2]["id"]] if i % 3 else [c["id"] for c in cols]
        items.append(item)
    return {"encrypted": False, "collections": cols, "items": items}


def main() -> None:
    source_text = SOURCE.read_text(encoding="utf-8")
    source = json.loads(source_text)
    OUT.mkdir(parents=True, exist_ok=True)

    files: dict[str, dict] = {}

    files["pbkdf2.fake.json"] = password_protect(
        source_text, PASSWORDS["pbkdf2.fake.json"], PBKDF2, "pbkdf2"
    )
    files["argon2id.fake.json"] = password_protect(
        source_text, PASSWORDS["argon2id.fake.json"], ARGON2, "argon2id"
    )
    files["unknown-things.fake.json"] = password_protect(
        dumps(unknown_things(source)), PASSWORDS["unknown-things.fake.json"], PBKDF2, "unknown"
    )
    files["organization.fake.json"] = password_protect(
        dumps(org_export(source)), PASSWORDS["organization.fake.json"], PBKDF2, "org"
    )
    files["empty-vault.fake.json"] = password_protect(
        dumps({"encrypted": False, "folders": [], "items": []}),
        PASSWORDS["empty-vault.fake.json"],
        PBKDF2,
        "empty",
    )

    tampered = copy.deepcopy(files["pbkdf2.fake.json"])
    iv, data, mac = tampered["data"][2:].split("|")
    raw = bytearray(base64.b64decode(data))
    raw[0] ^= 1
    tampered["data"] = f"2.{iv}|{base64.b64encode(bytes(raw)).decode()}|{mac}"
    files["tampered.fake.json"] = tampered

    newer = copy.deepcopy(files["pbkdf2.fake.json"])
    newer["data"] = "7.RkFLRS1mdXR1cmUtZm9ybWF0"
    newer["encKeyValidation_DO_NOT_EDIT"] = "7.RkFLRS1mdXR1cmUtZm9ybWF0"
    files["newer-format.fake.json"] = newer

    hostile = copy.deepcopy(files["argon2id.fake.json"])
    hostile["kdfMemory"] = 99_999  # ~100 GB if we did not check the bounds
    files["kdf-out-of-range.fake.json"] = hostile

    files["account-restricted.fake.json"] = {
        "encrypted": True,
        "encKeyValidation_DO_NOT_EDIT": files["pbkdf2.fake.json"]["encKeyValidation_DO_NOT_EDIT"],
        "folders": [{"id": "x", "name": "2.RkFLRQ==|RkFLRQ==|RkFLRQ=="}],
        "items": [],
    }

    for name, doc in files.items():
        (OUT / name).write_text(dumps(doc) + "\n", encoding="utf-8")
        print("wrote", OUT / name)


if __name__ == "__main__":
    main()

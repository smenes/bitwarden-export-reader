"""Bitwarden item types and their fields, in display order.

Taken from bitwarden/clients @ e3d37ad43e1cbf3780728890f9979436b380b21a:
  libs/common/src/vault/enums/cipher-type.ts            (item types)
  libs/common/src/models/export/*.export.ts             (fields of each type)
  libs/common/src/vault/enums/field-type.enum.ts        (custom field types)
  libs/common/src/vault/enums/linked-id-type.enum.ts    (linked custom fields)
  libs/common/src/vault/enums/cipher-reprompt-type.ts
  libs/common/src/models/domain/domain-service.ts       (URI match detection)

Anything not listed here is still shown, generically (see presenter.py).
To support a new Bitwarden field properly, add it here and add its label
("field.<type>.<name>") to the locale files.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FieldSpec:
    name: str
    sensitive: bool = False  # hidden by default, with "Show" and "Copy"
    essential: bool = True  # False = under "More details"


# CipherType -> name of the sub-object holding its fields.
TYPE_KEYS = {
    1: "login",
    2: "secureNote",
    3: "card",
    4: "identity",
    5: "sshKey",
    6: "bankAccount",
    7: "driversLicense",
    8: "passport",
}

# Fields of each sub-object. Login URIs and passkeys, and the card expiry
# date, get special treatment in presenter.py.
TYPE_FIELDS: dict[str, list[FieldSpec]] = {
    "login": [
        FieldSpec("username"),
        FieldSpec("password", sensitive=True),
        FieldSpec("totp", sensitive=True),
        FieldSpec("httpAuthenticationEnabled", essential=False),
    ],
    "secureNote": [],  # only "type" (always 0 = generic); the text is in "notes"
    "card": [
        FieldSpec("cardholderName"),
        FieldSpec("brand"),
        FieldSpec("number", sensitive=True),
        FieldSpec("code", sensitive=True),
    ],
    "identity": [
        FieldSpec("title"),
        FieldSpec("firstName"),
        FieldSpec("middleName"),
        FieldSpec("lastName"),
        FieldSpec("username"),
        FieldSpec("company"),
        FieldSpec("email"),
        FieldSpec("phone"),
        FieldSpec("address1"),
        FieldSpec("address2"),
        FieldSpec("address3"),
        FieldSpec("city"),
        FieldSpec("state"),
        FieldSpec("postalCode"),
        FieldSpec("country"),
        FieldSpec("ssn", sensitive=True),
        FieldSpec("passportNumber", sensitive=True),
        FieldSpec("licenseNumber", sensitive=True),
    ],
    "sshKey": [
        FieldSpec("publicKey"),
        FieldSpec("keyFingerprint"),
        FieldSpec("privateKey", sensitive=True),
    ],
    "bankAccount": [
        FieldSpec("bankName"),
        FieldSpec("nameOnAccount"),
        FieldSpec("accountType"),
        FieldSpec("accountNumber", sensitive=True),
        FieldSpec("routingNumber"),
        FieldSpec("branchNumber"),
        FieldSpec("swiftCode"),
        FieldSpec("iban", sensitive=True),
        FieldSpec("pin", sensitive=True),
        FieldSpec("bankContactPhone"),
    ],
    "driversLicense": [
        FieldSpec("firstName"),
        FieldSpec("middleName"),
        FieldSpec("lastName"),
        FieldSpec("dateOfBirth"),
        FieldSpec("licenseNumber", sensitive=True),
        FieldSpec("licenseClass"),
        FieldSpec("issuingCountry"),
        FieldSpec("issuingState"),
        FieldSpec("issuingAuthority"),
        FieldSpec("issueDate"),
        FieldSpec("expirationDate"),
    ],
    "passport": [
        FieldSpec("surname"),
        FieldSpec("givenName"),
        FieldSpec("dateOfBirth"),
        FieldSpec("sex"),
        FieldSpec("birthPlace"),
        FieldSpec("nationality"),
        FieldSpec("passportNumber", sensitive=True),
        FieldSpec("passportType"),
        FieldSpec("nationalIdentificationNumber", sensitive=True),
        FieldSpec("issuingCountry"),
        FieldSpec("issuingAuthority"),
        FieldSpec("issueDate"),
        FieldSpec("expirationDate"),
    ],
}

# Keys handled separately (not shown as plain fields).
SPECIAL_KEYS = {
    "login": {"uris", "fido2Credentials"},
    "secureNote": {"type"},
    "card": {"expMonth", "expYear"},
}

# Passkey (fido2Credentials) fields: (name, sensitive).
PASSKEY_FIELDS = [
    ("rpName", False),
    ("rpId", False),
    ("userName", False),
    ("userDisplayName", False),
    ("creationDate", False),
    ("discoverable", False),
    ("counter", False),
    ("credentialId", False),
    ("userHandle", False),
    ("keyType", False),
    ("keyAlgorithm", False),
    ("keyCurve", False),
    ("keyValue", True),
]

# Keys of an item itself that the presenter knows. Others (including the
# technical "key" and "data") are shown generically under "More details".
ITEM_KEYS = {
    "id",
    "organizationId",
    "folderId",
    "collectionIds",
    "type",
    "reprompt",
    "name",
    "notes",
    "favorite",
    "fields",
    "passwordHistory",
    "creationDate",
    "revisionDate",
    "deletedDate",
    "archivedDate",
    *TYPE_KEYS.values(),
}

DATE_KEYS = {"creationDate", "revisionDate", "deletedDate", "archivedDate", "lastUsedDate"}

# Custom field types (FieldType).
FIELD_TEXT, FIELD_HIDDEN, FIELD_BOOLEAN, FIELD_LINKED = 0, 1, 2, 3

# Linked custom fields (LinkedIdType) -> (type key, field name).
LINKED_IDS = {
    100: ("login", "username"),
    101: ("login", "password"),
    300: ("card", "cardholderName"),
    301: ("card", "expMonth"),
    302: ("card", "expYear"),
    303: ("card", "code"),
    304: ("card", "brand"),
    305: ("card", "number"),
    400: ("identity", "title"),
    401: ("identity", "middleName"),
    402: ("identity", "address1"),
    403: ("identity", "address2"),
    404: ("identity", "address3"),
    405: ("identity", "city"),
    406: ("identity", "state"),
    407: ("identity", "postalCode"),
    408: ("identity", "country"),
    409: ("identity", "company"),
    410: ("identity", "email"),
    411: ("identity", "phone"),
    412: ("identity", "ssn"),
    413: ("identity", "username"),
    414: ("identity", "passportNumber"),
    415: ("identity", "licenseNumber"),
    416: ("identity", "firstName"),
    417: ("identity", "lastName"),
    418: ("identity", "fullName"),
}

# URI match detection (UriMatchStrategy). None = the user's default setting.
URI_MATCH = {0: "domain", 1: "host", 2: "starts_with", 3: "exact", 4: "regex", 5: "never"}

# Words that suggest a secret: an unknown field whose name contains one of
# them is hidden by default, to be safe.
SECRET_HINTS = (
    "password",
    "passwd",
    "secret",
    "key",
    "pin",
    "code",
    "number",
    "cvv",
    "ssn",
    "iban",
    "token",
    "otp",
    "totp",
    "private",
    "seed",
    "recovery",
)


def looks_secret(name: str) -> bool:
    lowered = name.lower()
    return any(hint in lowered for hint in SECRET_HINTS)

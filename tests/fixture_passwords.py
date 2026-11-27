"""Passwords of the FAKE test exports in tests/fixtures/.

These protect fake data only. They are public on purpose.
Never put a real vault, or a real password, anywhere in this repository.
"""

PASSWORDS = {
    # tests/fixtures/synthetic/ (made by make_synthetic_fixtures.py)
    "pbkdf2.fake.json": "fausses-donnees-pbkdf2",
    "argon2id.fake.json": "fausses-donnees-argon2id",
    "unknown-things.fake.json": "fausses-donnees-inconnues",
    "organization.fake.json": "fausses-donnees-organisation",
    "empty-vault.fake.json": "fausses-donnees-vide",
    "tampered.fake.json": "fausses-donnees-pbkdf2",
    "newer-format.fake.json": "fausses-donnees-pbkdf2",
    "kdf-out-of-range.fake.json": "fausses-donnees-argon2id",
    # tests/fixtures/real/ (exported by Bitwarden from a dedicated TEST account)
    "bitwarden-pbkdf2.fake.json": "fausses-donnees-pbkdf2",
    "bitwarden-argon2id.fake.json": "fausses-donnees-argon2id",
    "bitwarden-organization.fake.json": "fausses-donnees-organisation",
}

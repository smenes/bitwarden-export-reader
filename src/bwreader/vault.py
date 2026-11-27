"""Read decrypted export JSON into simple Python structures, tolerantly.

Nothing here assumes a field exists or has the right type: an export from a
future Bitwarden version must still open.
"""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass, field


def fold(text: str) -> str:
    """Lower-case and remove accents, for searching and sorting ('Élément' ~ 'element')."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def as_dict(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def as_list(value: object) -> list:
    return value if isinstance(value, list) else []


def as_text(value: object) -> str:
    """A displayable string, or "" for missing values."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return str(value)
    return json.dumps(value, ensure_ascii=False)


@dataclass
class Vault:
    items: list[dict] = field(default_factory=list)
    folders: dict[str, str] = field(default_factory=dict)  # id -> name
    collections: dict[str, str] = field(default_factory=dict)  # id -> name
    skipped: int = 0  # entries in "items" that are not objects at all

    @property
    def is_organization(self) -> bool:
        return bool(self.collections) and not self.folders

    def folder_name(self, item: dict) -> str:
        return self.folders.get(as_text(item.get("folderId")), "")

    def collection_names(self, item: dict) -> list[str]:
        ids = [as_text(i) for i in as_list(item.get("collectionIds"))]
        return [self.collections[i] for i in ids if i in self.collections]


def _groups(entries: object) -> dict[str, str]:
    result = {}
    for entry in as_list(entries):
        entry = as_dict(entry)
        entry_id = as_text(entry.get("id"))
        if entry_id:
            result[entry_id] = as_text(entry.get("name"))
    return result


def parse_vault(text: str) -> Vault:
    document = as_dict(json.loads(text))
    vault = Vault(
        folders=_groups(document.get("folders")), collections=_groups(document.get("collections"))
    )
    for item in as_list(document.get("items")):
        if isinstance(item, dict):
            vault.items.append(item)
        else:
            vault.skipped += 1
    return vault

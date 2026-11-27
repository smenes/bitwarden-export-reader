"""Translations.

Each language is one JSON file in the `locales/` folder, named after its
language code (`fr.json`, `en.json`, `pt_BR.json`...). A file is a flat
dictionary { "key": "text" }. Adding a language = adding a file; no code
change is needed (see CONTRIBUTING.md).

Lookup order for a key: chosen language -> English -> a readable version of
the key itself. A missing or empty translation therefore never shows a blank.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

LOCALES_DIR = Path(__file__).resolve().parent / "locales"
FALLBACK_LANGUAGE = "en"
LANGUAGE_NAME_KEY = "language.name"


class _KeepUnknown(dict):
    """Leave unknown {placeholders} untouched instead of failing."""

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def humanize(name: str) -> str:
    """'bankContactPhone' -> 'Bank contact phone'; 'field.card.number' -> 'Number'."""
    last = name.rsplit(".", 1)[-1]
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", last).replace("_", " ").strip()
    return words[:1].upper() + words[1:].lower() if words else name


class Translator:
    def __init__(self, locales_dir: Path = LOCALES_DIR) -> None:
        self._catalogs: dict[str, dict[str, str]] = {}
        for path in sorted(locales_dir.glob("*.json")):
            catalog = self._load(path)
            if catalog is not None:
                self._catalogs[path.stem] = catalog
        self._fallback = self._catalogs.get(FALLBACK_LANGUAGE, {})
        self.language = FALLBACK_LANGUAGE

    @staticmethod
    def _load(path: Path) -> dict[str, str] | None:
        """Load one locale file; a broken file is skipped, never fatal."""
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(data, dict):
            return None
        # Keys starting with "_" are comments for translators. Empty texts
        # count as missing so that English is shown instead.
        return {
            k: v
            for k, v in data.items()
            if isinstance(k, str) and not k.startswith("_") and isinstance(v, str) and v.strip()
        }

    def available(self) -> list[tuple[str, str]]:
        """[(code, name in its own language)], sorted by name."""
        langs = [(code, cat.get(LANGUAGE_NAME_KEY, code)) for code, cat in self._catalogs.items()]
        return sorted(langs, key=lambda item: item[1].casefold())

    def set_language(self, code: str) -> None:
        self.language = code if code in self._catalogs else FALLBACK_LANGUAGE

    def has(self, key: str) -> bool:
        return key in self._catalogs.get(self.language, {}) or key in self._fallback

    def t(self, key: str, **values: object) -> str:
        text = self._catalogs.get(self.language, {}).get(key) or self._fallback.get(key)
        if text is None:
            return humanize(key)
        if values:
            try:
                return text.format_map(_KeepUnknown(values))
            except (ValueError, IndexError, AttributeError):
                return text
        return text

    def best_match(self, preferred: list[str]) -> str:
        """Pick a language from the system's preferred list, e.g. ['fr-CA', 'en-US']."""
        for tag in preferred:
            normalized = tag.replace("-", "_")
            base = normalized.split("_")[0].lower()
            for candidate in (normalized, base):
                for code in self._catalogs:
                    if code.lower() == candidate.lower():
                        return code
        return FALLBACK_LANGUAGE


# One shared translator for the whole app.
translator = Translator()


def t(key: str, **values: object) -> str:
    return translator.t(key, **values)

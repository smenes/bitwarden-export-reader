"""Translation files: complete, consistent, and no text hard-coded in the interface."""

import ast
import json
import re
from datetime import datetime
from pathlib import Path

import pytest

from bwreader import export_file
from bwreader.i18n import LOCALES_DIR, Translator, humanize

SRC = Path(__file__).resolve().parent.parent / "src" / "bwreader"
LOCALE_FILES = sorted(LOCALES_DIR.glob("*.json"))
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def entries(path: Path) -> dict:
    """A locale file without its comments (keys starting with "_")."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_")}


ENGLISH = entries(LOCALES_DIR / "en.json")


@pytest.mark.parametrize("path", LOCALE_FILES, ids=lambda p: p.name)
def test_locale_file_is_valid(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    assert all(isinstance(v, str) for v in data.values()), "every value must be text"
    assert data.get("language.name"), "the file must name its language"
    assert re.fullmatch(r"[a-z]{2,3}(_[A-Za-z0-9]{2,8})?", path.stem), "name it like fr.json"


@pytest.mark.parametrize("path", LOCALE_FILES, ids=lambda p: p.name)
def test_only_known_keys(path):
    unknown = set(entries(path)) - set(ENGLISH)
    assert not unknown, f"keys not in en.json (typo?): {sorted(unknown)}"


@pytest.mark.parametrize("path", LOCALE_FILES, ids=lambda p: p.name)
def test_same_placeholders_as_english(path):
    for key, text in entries(path).items():
        expected = set(PLACEHOLDER.findall(ENGLISH[key]))
        assert set(PLACEHOLDER.findall(text)) == expected, f"{path.name}: {key}"


@pytest.mark.parametrize("path", LOCALE_FILES, ids=lambda p: p.name)
def test_date_format_works(path):
    pattern = entries(path).get("format.datetime", ENGLISH["format.datetime"])
    assert datetime(2026, 1, 15, 10, 30).strftime(pattern)


def test_french_is_complete():
    missing = set(ENGLISH) - set(entries(LOCALES_DIR / "fr.json"))
    assert not missing, f"missing in fr.json: {sorted(missing)}"


def _literal_keys():
    """Every t("some.key") written with a fixed key in the source code."""
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "t"
                and node.args
                and isinstance(node.args[0], ast.Constant)
            ):
                yield path.name, node.args[0].value


@pytest.mark.parametrize("where, key", sorted(set(_literal_keys())))
def test_every_key_used_in_code_exists(where, key):
    assert key in ENGLISH, f"{where} uses {key!r}, missing from en.json"


def test_every_error_has_a_message():
    codes = {"read_failed", "unexpected"}
    codes |= {cls.code for cls in export_file.ExportError.__subclasses__()}
    for code in codes:
        assert f"error.{code}" in ENGLISH


# Calls that put text on screen: their text must come from t(...), never a literal.
TEXT_SETTERS = {
    "setText",
    "setPlaceholderText",
    "setToolTip",
    "setWindowTitle",
    "addItem",
    "QLabel",
    "QPushButton",
    "QCheckBox",
    "inform",
    "confirm",
    "plain_label",
    "small_button",
}


@pytest.mark.parametrize("path", sorted((SRC / "ui").glob("*.py")), ids=lambda p: p.name)
def test_no_hard_coded_text_in_interface(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if name not in TEXT_SETTERS:
            continue
        for arg in node.args:
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                assert not re.search(r"[A-Za-z]", arg.value), (
                    f"{path.name}:{node.lineno} shows {arg.value!r}; use t() instead"
                )


# --- the translator itself -------------------------------------------------


@pytest.fixture
def tiny(tmp_path):
    (tmp_path / "en.json").write_text(
        json.dumps({"language.name": "English", "a": "Apple {n}", "b": "Banana"}), "utf-8"
    )
    (tmp_path / "xx.json").write_text(
        json.dumps({"language.name": "Xx", "a": "Xapple {n}", "b": " ", "_c": "comment"}), "utf-8"
    )
    (tmp_path / "broken.json").write_text("{not json", "utf-8")
    return Translator(tmp_path)


def test_missing_or_empty_translation_falls_back_to_english(tiny):
    tiny.set_language("xx")
    assert tiny.t("a", n=2) == "Xapple 2"
    assert tiny.t("b") == "Banana"  # empty in xx.json
    assert tiny.t("field.card.someNewThing") == "Some new thing"  # nowhere


def test_broken_file_is_ignored(tiny):
    assert [code for code, _ in tiny.available()] == ["en", "xx"]


def test_unknown_placeholder_does_not_crash(tiny):
    assert tiny.t("a") == "Apple {n}"
    assert tiny.t("a", other=1) == "Apple {n}"


@pytest.mark.parametrize(
    "preferred, expected",
    [(["fr-CA", "en-US"], "fr"), (["de-DE", "fr-FR"], "fr"), (["de-DE"], "en"), ([], "en")],
)
def test_language_detection(preferred, expected):
    assert Translator().best_match(preferred) == expected


def test_humanize():
    assert humanize("bankContactPhone") == "Bank contact phone"
    assert humanize("field.generic.futureThing") == "Future thing"

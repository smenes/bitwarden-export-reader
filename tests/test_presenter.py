"""What the detail panel shows for each item: labels, hidden values, unknown things."""

import json
from pathlib import Path

import pytest

from bwreader import export_file as ef
from bwreader import presenter, schema
from bwreader.i18n import translator
from bwreader.vault import fold, parse_vault
from fixture_passwords import PASSWORDS

FIXTURES = Path(__file__).parent / "fixtures"
SOURCE_TEXT = (FIXTURES / "source" / "all-types.fake.json").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def english():
    translator.set_language("en")


def load(name: str):
    path = FIXTURES / "synthetic" / name
    return parse_vault(ef.decrypt_export(ef.read_export(path.read_bytes()), PASSWORDS[name]))


def rows(view):
    return [row for section in view.sections + view.details for row in section.rows]


def by_name(vault, fragment):
    return next(i for i in vault.items if fragment in (i.get("name") or ""))


def test_every_type_and_field_of_the_source_is_shown():
    """Every non-empty value of the fake export appears somewhere in the panel."""
    vault = parse_vault(SOURCE_TEXT)
    for item in vault.items:
        shown = {row.value for row in rows(presenter.present(item, vault))}
        sub = item.get(schema.TYPE_KEYS[item["type"]]) or {}
        for name, value in sub.items():
            if isinstance(value, str) and value and name not in ("expMonth", "expYear"):
                assert value in shown, f"{item['name']}: {name} not shown"


def test_all_eight_types_have_a_label():
    vault = parse_vault(SOURCE_TEXT)
    types = {item["type"] for item in vault.items}
    assert types == set(schema.TYPE_KEYS)
    for item in vault.items:
        assert translator.has(f"type.{schema.TYPE_KEYS[item['type']]}")


@pytest.mark.parametrize(
    "fragment, label",
    [
        ("Courriel", "Password"),
        ("Courriel", "Two-step login key (TOTP)"),
        ("Courriel", "FAKE Code de récupération"),
        ("Carte", "Card number"),
        ("Carte", "Security code (CVV)"),
        ("Identité", "Social security number"),
        ("SSH", "Private key"),
        ("bancaire", "Account number"),
        ("bancaire", "PIN"),
        ("Passeport", "Passport number"),
    ],
)
def test_sensitive_values_are_hidden(fragment, label):
    vault = parse_vault(SOURCE_TEXT)
    view = presenter.present(by_name(vault, fragment), vault)
    matching = [r for r in rows(view) if r.label == label]
    assert matching and all(r.sensitive for r in matching)


def test_password_history_and_passkey_key_are_hidden():
    vault = parse_vault(SOURCE_TEXT)
    view = presenter.present(by_name(vault, "Courriel"), vault)
    history = next(s for s in view.details if s.title == "Previous passwords")
    assert len(history.rows) == 2 and all(r.sensitive for r in history.rows)
    passkey = next(s for s in view.details if s.title == "Passkey 1")
    assert next(r for r in passkey.rows if r.label == "Private key").sensitive


def test_login_essentials_and_live_code():
    vault = parse_vault(SOURCE_TEXT)
    view = presenter.present(by_name(vault, "Courriel"), vault)
    main = view.sections[0].rows
    assert [r.label for r in main[:4]] == [
        "Username",
        "Password",
        "Two-step login key (TOTP)",
        "Current code",
    ]
    assert main[3].totp is not None
    assert [r.value for r in main if r.label == "Website"] == [
        "https://mail.example.com",
        "https://example.com/connexion",
        "androidapp://com.example.mail",
    ]
    assert any(r.label == "Folder" and r.value == "FAKE Personnel" for r in main)
    assert "Favorite" in view.badges


def test_card_expiry_and_custom_field_kinds():
    vault = parse_vault(SOURCE_TEXT)
    card = presenter.present(by_name(vault, "Carte"), vault)
    assert any(r.label == "Expiration" and r.value == "04/2030" for r in card.sections[0].rows)

    login = presenter.present(by_name(vault, "Courriel"), vault)
    custom = {r.label: r for r in login.sections[1].rows}
    assert custom["FAKE Compte pro"].value == "Yes"
    assert custom["FAKE Identifiant lié"].value == "Linked to: Username"
    assert custom["FAKE Code de récupération"].sensitive


def test_unknown_type_and_fields_are_shown_not_dropped():
    vault = load("unknown-things.fake.json")
    assert vault.skipped == 1

    future = by_name(vault, "type futur")
    view = presenter.present(future, vault)
    assert view.subtitle == "Other item (type 99)"
    values = {r.label: r for r in rows(view)}
    assert values["Hoverboard › Model"].value == "FAKE-Hover 3000"
    assert values["Hoverboard › Secret key"].sensitive
    assert values["Hoverboard › Colors 2"].value == "FAKE bleu"

    login = presenter.present(by_name(vault, "Courriel"), vault)
    all_rows = rows(login)
    assert any(r.value == "FAKE valeur future" for r in all_rows)
    assert any(r.value == "FAKE b" for r in all_rows)
    assert any(r.value == "Unknown (9)" for r in all_rows)
    assert any(r.label == "FAKE champ futur" and r.sensitive for r in all_rows)


def test_broken_item_does_not_crash():
    vault = load("unknown-things.fake.json")
    broken = next(i for i in vault.items if i.get("name") is None)
    view = presenter.present(broken, vault)
    assert view.title == "(no name)"


def test_html_in_names_is_kept_as_text():
    vault = load("unknown-things.fake.json")
    assert presenter.present(by_name(vault, "type futur"), vault).title == "<b>FAKE type futur</b>"


def test_organization_export_shows_collections():
    vault = load("organization.fake.json")
    assert vault.is_organization
    view = presenter.present(vault.items[0], vault)
    collections = next(r for r in view.sections[0].rows if r.label == "Collections")
    assert "FAKE Collection" in collections.value


def test_search_ignores_case_and_accents_but_not_passwords():
    vault = parse_vault(SOURCE_TEXT)
    login = by_name(vault, "Courriel")
    text = presenter.search_text(login, vault)
    assert fold("COURRIEL") in text and fold("demonstration") in text
    assert "fake.user@example.com" in text
    assert fold("FAKE-Mot-de-passe-123!") not in text


def test_french_labels():
    translator.set_language("fr")
    vault = parse_vault(SOURCE_TEXT)
    view = presenter.present(by_name(vault, "Courriel"), vault)
    assert view.subtitle == "Identifiant"
    assert view.sections[0].rows[1].label == "Mot de passe"


def test_every_schema_field_has_an_english_label():
    for type_key, specs in schema.TYPE_FIELDS.items():
        assert translator.has(f"type.{type_key}.plural")
        for spec in specs:
            assert translator.has(f"field.{type_key}.{spec.name}"), f"{type_key}.{spec.name}"
    for name, _ in schema.PASSKEY_FIELDS:
        assert translator.has(f"field.passkey.{name}")
    for type_key, name in schema.LINKED_IDS.values():
        assert translator.has(f"field.{type_key}.{name}")


def test_source_fixture_is_valid_json():
    assert json.loads(SOURCE_TEXT)["encrypted"] is False

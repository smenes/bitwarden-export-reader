"""Turn one vault item into what the detail panel shows: sections of rows.

This module knows nothing about Qt, so it is easy to test. Rules:
  - known fields (schema.py) are shown in a fixed order with translated labels;
  - empty values are not shown;
  - sensitive values are flagged, the panel hides them by default;
  - anything unknown is still shown ("generic" rows), never dropped, and is
    hidden by default if its name suggests a secret.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from . import schema, totp
from .i18n import t
from .vault import Vault, as_dict, as_list, as_text, fold

MAX_DEPTH = 8


@dataclass
class Row:
    label: str
    value: str
    sensitive: bool = False
    multiline: bool = False
    totp: totp.TotpParams | None = None  # set on the "current code" row
    copyable: bool = True  # no "Copy" button for dates, yes/no and similar


@dataclass
class Section:
    title: str  # "" = no heading
    rows: list[Row] = field(default_factory=list)


@dataclass
class ItemView:
    title: str
    subtitle: str
    badges: list[str]
    sections: list[Section]  # always visible
    details: list[Section]  # under "More details"


# --- small helpers ---------------------------------------------------------


def item_type(item: dict) -> int | None:
    value = item.get("type")
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def type_key(item: dict) -> str | None:
    return schema.TYPE_KEYS.get(item_type(item))


def type_label(item: dict, plural: bool = False) -> str:
    key = type_key(item)
    if key is None:
        return t("type.other.plural") if plural else t("type.other", number=item.get("type"))
    return t(f"type.{key}.plural" if plural else f"type.{key}")


def group_order(item: dict) -> int:
    """Position of the item's group in the list; unknown types come last."""
    number = item_type(item)
    return number if number in schema.TYPE_KEYS else 1000


def display_name(item: dict) -> str:
    return as_text(item.get("name")).strip() or t("item.no_name")


def sort_key(item: dict) -> str:
    return fold(display_name(item))


def is_archived(item: dict) -> bool:
    return bool(item.get("archivedDate"))


def yes_no(value: object) -> str:
    if value is True or as_text(value).lower() == "true":
        return t("value.yes")
    if value is False or as_text(value).lower() == "false":
        return t("value.no")
    return as_text(value)


def format_date(value: object) -> str:
    text = as_text(value)
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return text
    if moment.tzinfo is not None:
        moment = moment.astimezone()  # show it in this computer's time zone
    return moment.strftime(t("format.datetime"))


def search_text(item: dict, vault: Vault) -> str:
    """Everything the search box looks into (never passwords or other secrets)."""
    login = as_dict(item.get("login"))
    parts = [
        display_name(item),
        as_text(item.get("notes")),
        as_text(login.get("username")),
        *(as_text(as_dict(u).get("uri")) for u in as_list(login.get("uris"))),
        vault.folder_name(item),
        *vault.collection_names(item),
    ]
    for key, names in (
        ("card", ("cardholderName", "brand")),
        ("identity", ("firstName", "lastName", "email", "company", "username")),
        ("bankAccount", ("bankName", "nameOnAccount")),
    ):
        sub = as_dict(item.get(key))
        parts.extend(as_text(sub.get(name)) for name in names)
    return fold(" ".join(p for p in parts if p))


# --- rows ------------------------------------------------------------------


def _add(
    section: Section, label: str, value: object, sensitive: bool = False, copyable: bool = True
) -> None:
    """Add a row unless the value is empty."""
    if isinstance(value, bool):
        text, copyable = yes_no(value), False
    else:
        text = as_text(value)
    if text.strip():
        section.rows.append(Row(label, text, sensitive, multiline="\n" in text, copyable=copyable))


def _generic(section: Section, label: str, value: object, name: str, depth: int = 0) -> None:
    """Show any value, whatever its shape (used for unknown fields)."""
    if value is None or value == "" or value == [] or value == {}:
        return
    if depth >= MAX_DEPTH:
        _add(section, label, as_text(value), schema.looks_secret(name))
    elif isinstance(value, dict):
        for key, sub in value.items():
            _generic(section, f"{label} › {t(f'field.generic.{key}')}", sub, key, depth + 1)
    elif isinstance(value, list):
        for index, sub in enumerate(value, start=1):
            _generic(section, f"{label} {index}", sub, name, depth + 1)
    else:
        _add(section, label, value, schema.looks_secret(name))


def _unknown_keys(section: Section, obj: dict, known: set[str], label_prefix: str) -> None:
    for key, value in obj.items():
        if key not in known:
            _generic(section, t(f"{label_prefix}.{key}"), value, key)


def _custom_field(section: Section, entry: object) -> None:
    entry = as_dict(entry)
    name = as_text(entry.get("name")).strip() or t("field.custom.no_name")
    kind = entry.get("type")
    value = entry.get("value")

    if kind == schema.FIELD_TEXT:
        _add(section, name, value)
    elif kind == schema.FIELD_HIDDEN:
        _add(section, name, value, sensitive=True)
    elif kind == schema.FIELD_BOOLEAN:
        section.rows.append(
            Row(name, yes_no(value if value is not None else False), copyable=False)
        )
    elif kind == schema.FIELD_LINKED:
        target = schema.LINKED_IDS.get(entry.get("linkedId"))
        if target:
            linked = t(f"field.{target[0]}.{target[1]}")
        else:
            linked = t("value.unknown", value=as_text(entry.get("linkedId")))
        section.rows.append(Row(name, t("field.custom.linked_to", field=linked), copyable=False))
    else:  # a field type from the future: show it, hidden to be safe
        _add(section, name, value, sensitive=True)


def _login(sub: dict, main: Section, details: list[Section]) -> None:
    uris = [as_dict(u) for u in as_list(sub.get("uris"))]
    for uri in uris:
        _add(main, t("field.login.uri"), uri.get("uri"))

    rules = Section(t("section.uris"))
    for uri in uris:
        match = uri.get("match")
        if match is None:
            rule = t("uri_match.default")
        elif match in schema.URI_MATCH and not isinstance(match, bool):
            rule = t(f"uri_match.{schema.URI_MATCH[match]}")
        else:
            rule = t("value.unknown", value=as_text(match))
        address = as_text(uri.get("uri")) or t("item.no_name")
        rules.rows.append(Row(t("field.login.uri_rule", uri=address), rule, copyable=False))
        _add(rules, t("field.login.uriChecksum"), uri.get("uriChecksum"))
        _unknown_keys(rules, uri, {"uri", "match", "uriChecksum"}, "field.login")
    if rules.rows:
        details.append(rules)

    for index, passkey in enumerate(as_list(sub.get("fido2Credentials")), start=1):
        passkey = as_dict(passkey)
        section = Section(t("section.passkey", number=index))
        for name, sensitive in schema.PASSKEY_FIELDS:
            value = passkey.get(name)
            copyable = True
            if name == "creationDate" and value:
                value, copyable = format_date(value), False
            elif name == "discoverable" and value is not None:
                value, copyable = yes_no(value), False
            _add(section, t(f"field.passkey.{name}"), value, sensitive, copyable)
        _unknown_keys(section, passkey, {n for n, _ in schema.PASSKEY_FIELDS}, "field.passkey")
        details.append(section)


def _card_expiry(sub: dict) -> str:
    month = as_text(sub.get("expMonth")).strip()
    year = as_text(sub.get("expYear")).strip()
    if month and year:
        return f"{month.zfill(2)}/{year}"
    return month or year


def present(item: dict, vault: Vault) -> ItemView:
    tkey = type_key(item)
    main = Section("")
    custom = Section(t("section.custom_fields"))
    more = Section("")
    details: list[Section] = []

    if tkey is not None:
        raw_sub = item.get(tkey)
        sub = as_dict(raw_sub)
        if raw_sub is not None and not isinstance(raw_sub, dict):
            _generic(more, t(f"field.item.{tkey}"), raw_sub, tkey)

        for spec in schema.TYPE_FIELDS[tkey]:
            target = main if spec.essential else more
            _add(target, t(f"field.{tkey}.{spec.name}"), sub.get(spec.name), spec.sensitive)
            if tkey == "login" and spec.name == "totp":
                params = totp.parse(as_text(sub.get("totp")))
                if params is not None:
                    main.rows.append(Row(t("field.login.totp_code"), "", totp=params))
            if tkey == "card" and spec.name == "number":
                _add(main, t("field.card.expiry"), _card_expiry(sub))

        if tkey == "login":
            _login(sub, main, details)

        known = {s.name for s in schema.TYPE_FIELDS[tkey]} | schema.SPECIAL_KEYS.get(tkey, set())
        _unknown_keys(more, sub, known, f"field.{tkey}")
    else:
        # A type this version does not know: show everything it carries.
        for key, value in item.items():
            if key not in schema.ITEM_KEYS:
                _generic(main, t(f"field.generic.{key}"), value, key)

    notes = as_text(item.get("notes"))
    if notes.strip():
        main.rows.append(Row(t("field.item.notes"), notes, multiline=True))

    for entry in as_list(item.get("fields")):
        _custom_field(custom, entry)

    if vault.is_organization or item.get("collectionIds"):
        names = vault.collection_names(item)
        _add(main, t("field.item.collections"), ", ".join(names))
    else:
        _add(main, t("field.item.folder"), vault.folder_name(item))

    history = Section(t("section.password_history"))
    for entry in as_list(item.get("passwordHistory")):
        entry = as_dict(entry)
        when = format_date(entry.get("lastUsedDate")) if entry.get("lastUsedDate") else ""
        _add(history, when or t("field.history.unknown_date"), entry.get("password"), True)
        _unknown_keys(history, entry, {"password", "lastUsedDate"}, "field.history")
    if history.rows:
        details.append(history)

    reprompt = item.get("reprompt")
    if reprompt == 1:
        more.rows.append(Row(t("field.item.reprompt"), t("value.yes"), copyable=False))
    elif reprompt not in (None, 0):
        unknown = t("value.unknown", value=reprompt)
        more.rows.append(Row(t("field.item.reprompt"), unknown, copyable=False))
    for key in ("creationDate", "revisionDate", "archivedDate", "deletedDate"):
        if item.get(key):
            when = format_date(item.get(key))
            more.rows.append(Row(t(f"field.item.{key}"), when, copyable=False))
    if tkey is not None:
        _unknown_keys(more, item, schema.ITEM_KEYS, "field.generic")
    _add(more, t("field.item.id"), item.get("id"))
    _add(more, t("field.item.organizationId"), item.get("organizationId"))
    if more.rows:
        details.insert(0, more)

    badges = []
    if item.get("favorite") is True:
        badges.append(t("badge.favorite"))
    if is_archived(item):
        badges.append(t("badge.archived"))
    if item.get("deletedDate"):
        badges.append(t("badge.deleted"))

    sections = [s for s in (main, custom) if s.rows]
    return ItemView(display_name(item), type_label(item), badges, sections, details)

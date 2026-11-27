"""The app must never talk to the network."""

import ast
from pathlib import Path

import pytest

from bwreader import export_file as ef
from fixture_passwords import PASSWORDS

SRC = Path(__file__).resolve().parent.parent / "src" / "bwreader"

FORBIDDEN_MODULES = {
    "socket",
    "ssl",
    "http",
    "urllib.request",
    "urllib.robotparser",
    "ftplib",
    "smtplib",
    "poplib",
    "imaplib",
    "telnetlib",
    "xmlrpc",
    "asyncio",
    "requests",
    "httpx",
    "aiohttp",
    "webbrowser",
    "PySide6.QtNetwork",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
}
# urllib.parse only splits text (used to read otpauth:// TOTP keys); it has no network code.
ALLOWED = {"urllib.parse", "urllib.parse.parse_qs", "urllib.parse.urlsplit"}


def _imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module
            yield from (f"{node.module}.{alias.name}" for alias in node.names)


@pytest.mark.parametrize("path", sorted(SRC.rglob("*.py")), ids=lambda p: p.name)
def test_no_network_module_is_imported(path):
    for name in _imports(path):
        if name == "urllib":
            raise AssertionError(f"{path.name} imports urllib; import urllib.parse explicitly")
        if name in ALLOWED:
            continue
        for forbidden in FORBIDDEN_MODULES:
            assert name != forbidden and not name.startswith(forbidden + "."), (
                f"{path.name} imports {name}"
            )


def test_decrypting_works_without_network(no_sockets):
    path = Path(__file__).parent / "fixtures" / "synthetic" / "argon2id.fake.json"
    export = ef.read_export(path.read_bytes())
    assert ef.decrypt_export(export, PASSWORDS[path.name])

"""End-to-end checks of the window, without showing it on screen."""

from pathlib import Path

import pytest

from bwreader.i18n import translator
from bwreader.ui import save as save_module
from bwreader.ui.main_window import MainWindow
from fixture_passwords import PASSWORDS

FIXTURES = Path(__file__).parent / "fixtures"
SOURCE = FIXTURES / "source" / "all-types.fake.json"
SYNTHETIC = FIXTURES / "synthetic"


@pytest.fixture
def window(qtbot):
    translator.set_language("en")
    win = MainWindow()
    qtbot.addWidget(win)
    return win


def open_with_password(qtbot, window, name, password):
    window.open_page.load_path(str(SYNTHETIC / name))
    window.open_page.password_edit.setText(password)
    window.open_page.start_decrypt()
    qtbot.waitUntil(lambda: window.open_page._thread is None, timeout=30_000)


def test_open_then_save_then_close(qtbot, window, tmp_path, monkeypatch, no_sockets):
    open_with_password(qtbot, window, "argon2id.fake.json", PASSWORDS["argon2id.fake.json"])
    assert window.stack.currentWidget() is window.vault_page
    assert window.open_page.password_edit.text() == ""

    target = tmp_path / "out.json"
    monkeypatch.setattr(save_module.dialogs, "confirm", lambda *a, **k: True)
    monkeypatch.setattr(save_module.dialogs, "inform", lambda *a, **k: None)
    monkeypatch.setattr(
        save_module.QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), "")
    )
    window.vault_page.save()
    assert target.read_bytes() == SOURCE.read_bytes()

    window.vault_page.close_vault()
    assert window.stack.currentWidget() is window.open_page
    assert window.open_page._export is None


def test_save_cancelled_at_warning_writes_nothing(qtbot, window, tmp_path, monkeypatch):
    open_with_password(qtbot, window, "pbkdf2.fake.json", PASSWORDS["pbkdf2.fake.json"])
    monkeypatch.setattr(save_module.dialogs, "confirm", lambda *a, **k: False)

    def must_not_be_called(*a, **k):
        raise AssertionError("file dialog opened after cancel")

    monkeypatch.setattr(save_module.QFileDialog, "getSaveFileName", must_not_be_called)
    window.vault_page.save()
    assert list(tmp_path.iterdir()) == []


def test_wrong_password_shows_message(qtbot, window):
    open_with_password(qtbot, window, "pbkdf2.fake.json", "nope")
    assert window.stack.currentWidget() is window.open_page
    assert window.open_page.status.text() == translator.t("error.wrong_password")


def test_account_restricted_is_explained_before_password(qtbot, window):
    window.open_page.load_path(str(SYNTHETIC / "account-restricted.fake.json"))
    assert not window.open_page.password_edit.isEnabled()
    assert window.open_page.status.text() == translator.t("error.account_restricted")


def test_unencrypted_opens_directly(qtbot, window):
    window.open_page.load_path(str(SOURCE))
    assert window.stack.currentWidget() is window.vault_page
    assert window.vault_page.notice.isVisibleTo(window.vault_page)


def test_language_switch_updates_texts(qtbot, window):
    index = window.language_combo.findData("fr")
    window.language_combo.setCurrentIndex(index)
    assert window.open_page.open_button.text() == "Ouvrir"
    window.language_combo.setCurrentIndex(window.language_combo.findData("en"))
    assert window.open_page.open_button.text() == "Open"

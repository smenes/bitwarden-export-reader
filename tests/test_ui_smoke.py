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


def visible_names(window):
    tree = window.vault_page.tree
    names = []
    for i in range(tree.topLevelItemCount()):
        header = tree.topLevelItem(i)
        names.extend(header.child(j).text(0) for j in range(header.childCount()))
    return names


def test_search_and_folder_filter(qtbot, window):
    window.open_page.load_path(str(SOURCE))
    page = window.vault_page
    assert len(visible_names(window)) == 10

    page.search.setText("element archive")  # no accents, any case
    page.rebuild_list()
    assert visible_names(window) == ["FAKE Élément archivé  (Archived)"]

    page.search.clear()
    page.filter_combo.setCurrentIndex(page.filter_combo.findText("FAKE Finances"))
    assert sorted(visible_names(window)) == [
        "FAKE Banque en ligne (réauthentification)",
        "FAKE Compte bancaire",
        "★ FAKE Carte Visa",
    ]
    page.filter_combo.setCurrentIndex(page.filter_combo.findText("Favorites"))
    assert sorted(visible_names(window)) == ["★ FAKE Carte Visa", "★ FAKE Courriel principal"]


def test_copy_then_automatic_clear(qtbot, window, monkeypatch):
    from PySide6.QtGui import QGuiApplication

    from bwreader import clipboard as clipboard_module

    monkeypatch.setattr(clipboard_module, "CLEAR_AFTER_SECONDS", 0)
    window.open_page.load_path(str(SOURCE))
    guard = window.vault_page.clipboard
    guard.copy("FAKE-secret")
    assert QGuiApplication.clipboard().text() == "FAKE-secret"
    qtbot.waitUntil(lambda: QGuiApplication.clipboard().text() == "", timeout=2000)


def test_clear_does_not_erase_something_copied_later(qtbot, window):
    from PySide6.QtGui import QGuiApplication

    window.open_page.load_path(str(SOURCE))
    guard = window.vault_page.clipboard
    guard.copy("FAKE-secret")
    QGuiApplication.clipboard().setText("something else")
    guard.clear_if_ours()
    assert QGuiApplication.clipboard().text() == "something else"


def test_closing_the_file_clears_our_copy(qtbot, window):
    from PySide6.QtGui import QGuiApplication

    window.open_page.load_path(str(SOURCE))
    window.vault_page.clipboard.copy("FAKE-secret")
    window.vault_page.close_vault()
    assert QGuiApplication.clipboard().text() == ""


def test_selecting_every_item_never_crashes(qtbot, window):
    open_with_password(
        qtbot, window, "unknown-things.fake.json", PASSWORDS["unknown-things.fake.json"]
    )
    page = window.vault_page
    for index in range(len(page._vault.items)):
        page._current = index
        page._show_current()


def categories(window):
    tree = window.vault_page.tree
    return [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())]


def click(qtbot, tree, item, on_arrow=False):
    from PySide6.QtCore import Qt

    rect = tree.visualItemRect(item)
    point = rect.center()
    if on_arrow:  # the arrow sits in the indentation, left of the text
        point.setX(rect.left() - tree.indentation() // 2)
    qtbot.mouseClick(tree.viewport(), Qt.MouseButton.LeftButton, pos=point)


def test_categories_start_folded_and_open_with_one_click(qtbot, window):
    window.show()
    qtbot.waitExposed(window)
    window.open_page.load_path(str(SOURCE))
    page = window.vault_page
    tree = page.tree
    assert categories(window) and not any(c.isExpanded() for c in categories(window))

    first = categories(window)[0]
    click(qtbot, tree, first)
    assert first.isExpanded()
    click(qtbot, tree, first)
    assert not first.isExpanded()

    # Clicking the arrow itself toggles once, not twice.
    click(qtbot, tree, first, on_arrow=True)
    assert first.isExpanded()

    # Changing the folder filter keeps the user's choice.
    page.filter_combo.setCurrentIndex(page.filter_combo.findText("Favorites"))
    page.filter_combo.setCurrentIndex(page.filter_combo.findText("All"))
    assert [c.isExpanded() for c in categories(window)] == [True] + [False] * (
        len(categories(window)) - 1
    )


def test_search_unfolds_matches_then_restores(qtbot, window):
    window.open_page.load_path(str(SOURCE))
    page = window.vault_page
    page.search.setText("fake")
    page.rebuild_list()
    assert all(c.isExpanded() for c in categories(window))

    page.search.clear()
    page.rebuild_list()
    assert not any(c.isExpanded() for c in categories(window))


def test_reopening_a_file_folds_everything_again(qtbot, window):
    window.open_page.load_path(str(SOURCE))
    categories(window)[0].setExpanded(True)
    window.vault_page.close_vault()
    window.open_page.load_path(str(SOURCE))
    assert not any(c.isExpanded() for c in categories(window))


def test_about_window_shows_version_and_license(qtbot, window):
    from bwreader import __version__
    from bwreader.ui.about import AboutDialog

    dialog = AboutDialog(window)
    qtbot.addWidget(dialog)
    texts = " ".join(label.text() for label in dialog.findChildren(type(window.language_label)))
    assert __version__ in texts and "MIT" in texts
    assert window.about_button.text() == "About"


def test_licenses_are_shown_when_bundled(qtbot, tmp_path, monkeypatch):
    from bwreader.ui import about

    licenses = tmp_path / "LICENSES.txt"
    licenses.write_text("FAKE license list\nQt: LGPL-3.0-only\n", encoding="utf-8")
    monkeypatch.setattr(about, "LICENSES_FILE", licenses)
    dialog = about.LicensesDialog()
    qtbot.addWidget(dialog)
    assert dialog.text.toPlainText().startswith("FAKE license list")


def test_licenses_explained_when_running_from_source(qtbot, tmp_path, monkeypatch):
    from bwreader.ui import about

    monkeypatch.setattr(about, "LICENSES_FILE", tmp_path / "missing.txt")
    dialog = about.LicensesDialog()
    qtbot.addWidget(dialog)
    assert dialog.text.text() == translator.t("app.licenses_missing")

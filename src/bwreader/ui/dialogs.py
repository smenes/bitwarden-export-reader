"""Message boxes whose button labels come from our translation files.

(Qt's built-in "OK"/"Cancel" would need Qt's own translation files.)
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox, QWidget

from ..i18n import t


def _box(parent: QWidget, icon: QMessageBox.Icon, title: str, text: str) -> QMessageBox:
    box = QMessageBox(icon, title, text, QMessageBox.StandardButton.NoButton, parent)
    box.setTextFormat(Qt.TextFormat.PlainText)
    return box


def inform(parent: QWidget, title: str, text: str, warning: bool = False) -> None:
    icon = QMessageBox.Icon.Warning if warning else QMessageBox.Icon.Information
    box = _box(parent, icon, title, text)
    box.addButton(t("button.ok"), QMessageBox.ButtonRole.AcceptRole)
    box.exec()


def confirm(parent: QWidget, title: str, text: str, ok_label: str) -> bool:
    """Ask before a risky action. 'Cancel' is the default, safe answer."""
    box = _box(parent, QMessageBox.Icon.Warning, title, text)
    ok = box.addButton(ok_label, QMessageBox.ButtonRole.AcceptRole)
    cancel = box.addButton(t("button.cancel"), QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(cancel)
    box.setEscapeButton(cancel)
    box.exec()
    return box.clickedButton() is ok

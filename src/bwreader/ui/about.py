"""'About' window: version, license, and the licenses of the bundled software."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..i18n import t
from .widgets import plain_label

# Written and bundled by packaging/bwreader.spec. It does not exist when the
# app runs from the source code.
LICENSES_FILE = Path(__file__).resolve().parent.parent / "LICENSES.txt"


class AboutDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("app.about_title"))

        icon = QLabel()
        if parent is not None:
            icon.setPixmap(parent.windowIcon().pixmap(64, 64))
        icon.setAlignment(Qt.AlignmentFlag.AlignTop)
        title = plain_label(t("app.title"))
        font = title.font()
        font.setPointSizeF(font.pointSizeF() * 1.3)
        font.setBold(True)
        title.setFont(font)
        text = plain_label(t("app.about_text", version=__version__), selectable=True)

        column = QVBoxLayout()
        column.addWidget(title)
        column.addWidget(text)
        row = QHBoxLayout()
        row.addWidget(icon)
        row.addLayout(column, 1)

        buttons = QDialogButtonBox()
        self.licenses_button = buttons.addButton(
            t("app.licenses_button"), QDialogButtonBox.ButtonRole.ActionRole
        )
        close = buttons.addButton(t("button.close"), QDialogButtonBox.ButtonRole.RejectRole)
        close.setDefault(True)
        self.licenses_button.clicked.connect(self.show_licenses)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(row)
        layout.addWidget(buttons)
        self.setMinimumWidth(460)

    def show_licenses(self) -> None:
        LicensesDialog(self).exec()


class LicensesDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("app.licenses_title"))
        layout = QVBoxLayout(self)

        if LICENSES_FILE.is_file():
            self.text = QPlainTextEdit()
            self.text.setReadOnly(True)
            self.text.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
            self.text.setPlainText(LICENSES_FILE.read_text(encoding="utf-8"))
            layout.addWidget(self.text, 1)
            self.resize(760, 560)
        else:
            self.text = plain_label(t("app.licenses_missing"))
            layout.addWidget(self.text)

        buttons = QDialogButtonBox()
        buttons.addButton(t("button.close"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

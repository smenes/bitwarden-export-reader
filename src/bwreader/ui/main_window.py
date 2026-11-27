"""The main window: a language selector on top, and two screens."""

from __future__ import annotations

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..export_file import ExportFile
from ..i18n import t, translator
from .open_page import OpenPage
from .vault_page import VaultPage


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.resize(1000, 680)

        self.language_label = QLabel()
        self.language_combo = QComboBox()
        for code, name in translator.available():
            self.language_combo.addItem(name, code)
        self.language_combo.setCurrentIndex(self.language_combo.findData(translator.language))
        self.language_combo.currentIndexChanged.connect(self._language_changed)
        self.language_label.setBuddy(self.language_combo)

        top = QHBoxLayout()
        top.addStretch(1)
        top.addWidget(self.language_label)
        top.addWidget(self.language_combo)

        self.open_page = OpenPage()
        self.vault_page = VaultPage()
        self.stack = QStackedWidget()
        self.stack.addWidget(self.open_page)
        self.stack.addWidget(self.vault_page)
        self.open_page.opened.connect(self._show_vault)
        self.vault_page.closed.connect(self._show_open_page)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addLayout(top)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.retranslate()

    def retranslate(self) -> None:
        self.setWindowTitle(t("app.title"))
        self.language_label.setText(t("app.language"))
        self.open_page.retranslate()
        self.vault_page.retranslate()

    def _language_changed(self) -> None:
        translator.set_language(self.language_combo.currentData())
        self.retranslate()

    def _show_vault(self, export: ExportFile, text: str, path: str) -> None:
        self.vault_page.show_vault(export, text, path)
        self.stack.setCurrentWidget(self.vault_page)

    def _show_open_page(self) -> None:
        self.open_page.reset()
        self.stack.setCurrentWidget(self.open_page)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt name)
        self.open_page.wait_for_thread()
        self.vault_page.close_vault()  # also clears the clipboard if it holds our copy
        super().closeEvent(event)

"""The main window: two screens, and a bottom bar with the language selector."""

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
from .about import AboutDialog
from .open_page import OpenPage
from .vault_page import VaultPage
from .widgets import small_button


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

        self.open_page = OpenPage()
        self.vault_page = VaultPage()
        self.stack = QStackedWidget()
        self.stack.addWidget(self.open_page)
        self.stack.addWidget(self.vault_page)
        self.open_page.opened.connect(self._show_vault)
        self.vault_page.closed.connect(self._show_open_page)

        self.about_button = small_button("")
        self.about_button.clicked.connect(self.show_about)

        # Bottom bar: clipboard messages on the left; "About" and language on the right.
        bottom = QHBoxLayout()
        bottom.addWidget(self.vault_page.status, 1)
        bottom.addWidget(self.about_button)
        bottom.addSpacing(12)
        bottom.addWidget(self.language_label)
        bottom.addWidget(self.language_combo)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self.stack, 1)
        layout.addLayout(bottom)
        self.setCentralWidget(central)
        self.retranslate()

    def retranslate(self) -> None:
        self.setWindowTitle(t("app.title"))
        self.language_label.setText(t("app.language"))
        self.about_button.setText(t("app.about"))
        self.open_page.retranslate()
        self.vault_page.retranslate()

    def show_about(self) -> None:
        AboutDialog(self).exec()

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

"""Screen 2: the opened vault (minimal version: summary + save + close)."""

from __future__ import annotations

import json

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..export_file import KIND_UNENCRYPTED, ExportFile
from ..i18n import t
from .save import save_readable_copy


class VaultPage(QWidget):
    closed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._text = ""
        self._path = ""
        self._was_unencrypted = False
        self._count = 0

        self.save_button = QPushButton()
        self.save_button.clicked.connect(self.save)
        self.close_button = QPushButton()
        self.close_button.clicked.connect(self.close_vault)

        bar = QHBoxLayout()
        bar.addStretch(1)
        bar.addWidget(self.save_button)
        bar.addWidget(self.close_button)

        self.notice = QLabel()
        self.notice.setTextFormat(Qt.TextFormat.PlainText)
        self.notice.setWordWrap(True)
        self.summary = QLabel()
        self.summary.setTextFormat(Qt.TextFormat.PlainText)

        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.notice)
        layout.addWidget(self.summary)
        layout.addStretch(1)
        self.retranslate()

    def retranslate(self) -> None:
        self.save_button.setText(t("vault.save_readable"))
        self.close_button.setText(t("vault.close_file"))
        self.notice.setText(t("vault.was_unencrypted") if self._was_unencrypted else "")
        self.notice.setVisible(self._was_unencrypted)
        self.summary.setText(t("vault.item_count", count=self._count))

    def show_vault(self, export: ExportFile, text: str, path: str) -> None:
        self._text = text
        self._path = path
        self._was_unencrypted = export.kind == KIND_UNENCRYPTED
        self._count = len(json.loads(text).get("items", []))
        self.retranslate()

    def save(self) -> None:
        save_readable_copy(self, self._text, self._path)

    def close_vault(self) -> None:
        self._text = ""
        self._count = 0
        self.closed.emit()

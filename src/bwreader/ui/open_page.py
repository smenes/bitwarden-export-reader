"""Screen 1: choose the export file and type its password."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QFont, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..export_file import ExportError, ExportFile, read_export
from ..i18n import t
from . import theme
from .worker import DecryptThread


def _plain_label(word_wrap: bool = True) -> QLabel:
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)  # never interpret file content as HTML
    label.setWordWrap(word_wrap)
    return label


class OpenPage(QWidget):
    # (recognised export, readable JSON text, path of the file)
    opened = Signal(object, str, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._export: ExportFile | None = None
        self._path = ""
        self._thread: DecryptThread | None = None
        self._error_code: str | None = None

        self.title = _plain_label()
        title_font = QFont(self.font())
        title_font.setPointSizeF(title_font.pointSizeF() * 1.6)
        title_font.setBold(True)
        self.title.setFont(title_font)
        self.intro = _plain_label()

        self.choose_button = QPushButton()
        self.choose_button.setMinimumHeight(44)
        self.choose_button.clicked.connect(self.choose_file)
        self.file_label = _plain_label()

        self.password_label = _plain_label()
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setMinimumHeight(36)
        self.password_edit.textChanged.connect(self._update_state)
        self.password_edit.returnPressed.connect(self.start_decrypt)
        self.password_label.setBuddy(self.password_edit)
        self.show_password = QCheckBox()
        self.show_password.toggled.connect(self._toggle_password)

        self.open_button = QPushButton()
        self.open_button.setMinimumHeight(44)
        self.open_button.setDefault(True)
        self.open_button.clicked.connect(self.start_decrypt)

        self.status = _plain_label()

        column = QVBoxLayout()
        column.setSpacing(12)
        column.addStretch(1)
        column.addWidget(self.title)
        column.addWidget(self.intro)
        column.addSpacing(8)
        column.addWidget(self.choose_button)
        column.addWidget(self.file_label)
        column.addSpacing(8)
        column.addWidget(self.password_label)
        column.addWidget(self.password_edit)
        column.addWidget(self.show_password)
        column.addSpacing(8)
        column.addWidget(self.open_button)
        column.addWidget(self.status)
        column.addStretch(2)

        holder = QWidget()
        holder.setLayout(column)
        holder.setMaximumWidth(520)
        holder.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        row = QHBoxLayout(self)
        row.addStretch(1)
        row.addWidget(holder, 3)
        row.addStretch(1)

        # Recolour an error shown while the user switches light/dark mode.
        QGuiApplication.styleHints().colorSchemeChanged.connect(self._show_status)
        self.retranslate()
        self._update_state()

    # --- texts -----------------------------------------------------------
    def retranslate(self) -> None:
        self.title.setText(t("open.title"))
        self.intro.setText(t("open.intro"))
        self.choose_button.setText(t("open.choose_file"))
        self.password_label.setText(t("open.password_label"))
        self.show_password.setText(t("open.show_password"))
        self.open_button.setText(t("open.open_button"))
        self._show_file_name()
        self._show_status()

    def _show_file_name(self) -> None:
        if self._path:
            self.file_label.setText(t("open.selected_file", name=Path(self._path).name))
        else:
            self.file_label.setText(t("open.no_file"))

    def _show_status(self) -> None:
        if self._thread is not None:
            self.status.setStyleSheet("")
            self.status.setText(t("open.decrypting"))
        elif self._error_code:
            self.status.setStyleSheet(f"color: {theme.error_color()}; font-weight: bold;")
            self.status.setText(t(f"error.{self._error_code}"))
        else:
            self.status.setText("")

    # --- state -----------------------------------------------------------
    def _update_state(self) -> None:
        busy = self._thread is not None
        needs_password = self._export is not None and self._export.needs_password
        self.choose_button.setEnabled(not busy)
        for widget in (self.password_label, self.password_edit, self.show_password):
            widget.setEnabled(needs_password and not busy)
        self.open_button.setEnabled(needs_password and not busy and bool(self.password_edit.text()))

    def _toggle_password(self, visible: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        self.password_edit.setEchoMode(mode)

    def _set_error(self, code: str | None) -> None:
        self._error_code = code
        self._show_status()

    def reset(self) -> None:
        """Forget the file and the password (after 'Close file')."""
        self._export = None
        self._path = ""
        self.password_edit.clear()
        self.show_password.setChecked(False)
        self._set_error(None)
        self._show_file_name()
        self._update_state()

    # --- choosing a file -------------------------------------------------
    def choose_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, t("open.choose_file"), "", t("open.file_filter")
        )
        if path:
            self.load_path(path)

    def load_path(self, path: str) -> None:
        self._path = path
        self._export = None
        self.password_edit.clear()
        self._show_file_name()
        try:
            raw = Path(path).read_bytes()
        except OSError:
            self._set_error("read_failed")
            self._update_state()
            return
        try:
            self._export = read_export(raw)
        except ExportError as error:
            self._set_error(error.code)
            self._update_state()
            return
        finally:
            del raw

        self._set_error(None)
        self._update_state()
        if self._export.needs_password:
            self.password_edit.setFocus()
        else:
            # Unencrypted export: nothing to decrypt, show it directly.
            self.opened.emit(self._export, self._export.text, self._path)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802 (Qt name)
        urls = event.mimeData().urls()
        if self._thread is None and len(urls) == 1 and urls[0].isLocalFile():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802 (Qt name)
        urls = event.mimeData().urls()
        if urls and urls[0].isLocalFile():
            self.load_path(urls[0].toLocalFile())

    # --- decrypting ------------------------------------------------------
    def start_decrypt(self) -> None:
        if not self.open_button.isEnabled() or self._export is None:
            return
        self._thread = DecryptThread(self._export, self.password_edit.text(), self)
        self._thread.succeeded.connect(self._on_success)
        self._thread.failed.connect(self._on_failure)
        self._thread.finished.connect(self._on_finished)
        self._set_error(None)
        self._update_state()
        self._show_status()
        self._thread.start()

    def _on_success(self, text: str) -> None:
        self.password_edit.clear()
        self.show_password.setChecked(False)
        self.opened.emit(self._export, text, self._path)

    def _on_failure(self, code: str) -> None:
        self._set_error(code)

    def _on_finished(self) -> None:
        thread, self._thread = self._thread, None
        if thread is not None:
            thread.deleteLater()
        self._update_state()
        self._show_status()
        if self._error_code == "wrong_password":
            self.password_edit.setFocus()
            self.password_edit.selectAll()

    def wait_for_thread(self) -> None:
        """Used when the window closes during decryption."""
        if self._thread is not None:
            self._thread.wait()

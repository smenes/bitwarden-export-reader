"""Small building blocks of the detail panel."""

from __future__ import annotations

import re

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import totp
from ..i18n import t

MASK = "••••••••"
_LONG_TOKEN = re.compile(r"\S{41,}")
_ZERO_WIDTH_SPACE = "​"


def breakable(text: str) -> str:
    """Let very long words (keys, URLs) wrap: display only, never copied."""

    def split(match: re.Match) -> str:
        word = match.group(0)
        return _ZERO_WIDTH_SPACE.join(word[i : i + 32] for i in range(0, len(word), 32))

    return _LONG_TOKEN.sub(split, text)


def plain_label(text: str = "", selectable: bool = False) -> QLabel:
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)  # never interpret vault content as HTML
    label.setWordWrap(True)
    if selectable:
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def muted(label: QLabel) -> QLabel:
    """Grey text that still follows the light or dark theme (and stays readable
    by screen readers, unlike a disabled label)."""
    palette = label.palette()
    palette.setColor(
        QPalette.ColorRole.WindowText, palette.color(QPalette.ColorRole.PlaceholderText)
    )
    label.setPalette(palette)
    return label


def small_button(text: str) -> QPushButton:
    button = QPushButton(text)
    button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


class ValueWidget(QWidget):
    """A value with a 'Copy' button, and a 'Show' button if it is sensitive."""

    copy_requested = Signal(str)

    def __init__(self, value: str, sensitive: bool, copyable: bool = True) -> None:
        super().__init__()
        self._value = value
        self._sensitive = sensitive

        self.text = plain_label(selectable=not sensitive)
        self.text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        if sensitive:
            # A fixed-width font tells apart look-alikes such as l, 1 and I.
            self.text.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.text, 1)

        self.show_button: QPushButton | None = None
        if sensitive:
            self.show_button = small_button(t("item.show"))
            self.show_button.setCheckable(True)
            self.show_button.toggled.connect(self._refresh)
            layout.addWidget(self.show_button, 0, Qt.AlignmentFlag.AlignTop)
        if copyable:
            self.copy_button = small_button(t("item.copy"))
            self.copy_button.clicked.connect(lambda: self.copy_requested.emit(self._value))
            layout.addWidget(self.copy_button, 0, Qt.AlignmentFlag.AlignTop)
        self._refresh()

    def _refresh(self) -> None:
        revealed = not self._sensitive or (self.show_button and self.show_button.isChecked())
        self.text.setText(breakable(self._value) if revealed else MASK)
        self.text.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            if revealed
            else Qt.TextInteractionFlag.NoTextInteraction
        )
        if self.show_button is not None:
            self.show_button.setText(t("item.hide") if revealed else t("item.show"))


class TotpWidget(QWidget):
    """The current verification code, refreshed every second."""

    copy_requested = Signal(str)

    def __init__(self, params: totp.TotpParams) -> None:
        super().__init__()
        self._params = params
        self._code = ""

        self.code = QLabel()
        self.code.setTextFormat(Qt.TextFormat.PlainText)
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        font.setPointSizeF(font.pointSizeF() * 1.5)
        font.setWeight(QFont.Weight.Bold)
        self.code.setFont(font)
        self.code.setToolTip(t("item.totp_hint"))

        self.remaining = QProgressBar()
        self.remaining.setRange(0, params.period)
        self.remaining.setTextVisible(False)
        self.remaining.setFixedSize(80, 8)
        self.remaining.setToolTip(t("item.totp_hint"))
        self.seconds = plain_label()

        self.copy_button = small_button(t("item.copy"))
        self.copy_button.clicked.connect(lambda: self.copy_requested.emit(self._code))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.code)
        layout.addWidget(self.remaining, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.seconds)
        layout.addStretch(1)
        layout.addWidget(self.copy_button)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh)
        self._timer.start(1000)
        self._refresh()

    def _refresh(self) -> None:
        self._code, left = totp.current_code(self._params)
        # "123456" -> "123 456" to make it easier to read and type.
        middle = len(self._code) // 2
        shown = (
            f"{self._code[:middle]} {self._code[middle:]}" if len(self._code) >= 6 else self._code
        )
        self.code.setText(shown)
        self.remaining.setValue(left)
        self.seconds.setText(t("item.totp_remaining", seconds=left))


class Collapsible(QWidget):
    """A 'More details' heading that shows or hides its content."""

    toggled = Signal(bool)

    def __init__(self, title: str, content: QWidget, expanded: bool) -> None:
        super().__init__()
        self.button = QToolButton()
        self.button.setText(title)
        self.button.setCheckable(True)
        self.button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.button.setAutoRaise(True)
        self.button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.content = content

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.button)
        layout.addWidget(content)

        self.button.toggled.connect(self._set_expanded)
        self.button.setChecked(expanded)
        self._set_expanded(expanded)

    def _set_expanded(self, expanded: bool) -> None:
        self.button.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
        self.content.setVisible(expanded)
        self.toggled.emit(expanded)

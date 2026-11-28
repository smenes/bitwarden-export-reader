"""Follow the system's light or dark mode."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

# Qt's native Windows 10 style ("windowsvista") and the old "windows" style
# are always light, even when Windows is in dark mode. The Fusion style follows
# the light or dark palette that the system gives, and switches live when the
# user changes it. Other styles (Fusion on Linux, "windows11" on Windows 11)
# already follow the system and are kept.
ALWAYS_LIGHT_STYLES = {"windowsvista", "windows"}

ERROR_COLOR_LIGHT = "#c0392b"
ERROR_COLOR_DARK = "#ff7b72"  # same red, light enough to read on a dark background


def follow_system_theme(app: QApplication) -> None:
    if app.style().name().lower() in ALWAYS_LIGHT_STYLES:
        app.setStyle("Fusion")


def is_dark() -> bool:
    return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark


def error_color() -> str:
    return ERROR_COLOR_DARK if is_dark() else ERROR_COLOR_LIGHT

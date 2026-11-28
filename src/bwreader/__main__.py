"""Start the application:  python -m bwreader"""

from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path

from PySide6.QtCore import QLocale
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .i18n import t, translator
from .ui import dialogs, theme
from .ui.main_window import MainWindow

ASSETS = Path(__file__).resolve().parent / "assets"


def _install_error_handler(window: MainWindow) -> None:
    """Show unexpected errors in a dialog, without any of their content.

    Exception messages could contain vault data, so only the error *type* is
    shown. Nothing is ever written to a log file. A developer can set
    BWREADER_DEBUG=1 to see the full traceback in their terminal.
    """
    debug = os.environ.get("BWREADER_DEBUG") == "1"

    def handler(exc_type, exc, tb) -> None:
        if debug:
            traceback.print_exception(exc_type, exc, tb)
        dialogs.inform(
            window,
            t("error.unexpected_title"),
            t("error.unexpected_details", kind=exc_type.__name__),
            warning=True,
        )

    sys.excepthook = handler


def _windows_taskbar_identity() -> None:
    """Give the app its own taskbar icon on Windows (instead of Python's)."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("BitwardenExportReader")


def main() -> int:
    _windows_taskbar_identity()
    theme.prefer_portal_theme()
    app = QApplication(sys.argv)
    theme.follow_system_theme(app)
    app.setApplicationName("Bitwarden Export Reader")
    app.setDesktopFileName("bwreader")
    app.setWindowIcon(QIcon(str(ASSETS / "icon.png")))

    translator.set_language(translator.best_match(QLocale.system().uiLanguages()))

    window = MainWindow()
    _install_error_handler(window)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

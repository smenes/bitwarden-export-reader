"""Copy to the clipboard, then clear it automatically.

What this does:
  - after CLEAR_AFTER_SECONDS, the clipboard is cleared, but only if it still
    holds what we copied (so we never erase something you copied later);
  - it is also cleared when the app closes;
  - on Windows, the copy is marked so that it does not go into the clipboard
    history (Win+V) nor the cloud clipboard; on KDE, it is marked as a secret
    for clipboard managers. This is what KeePassXC does too.

Limits (also explained in the README):
  - while it is in the clipboard, any program can read it;
  - other clipboard managers may keep a copy (GNOME has no standard hint);
  - if the app crashes, the clipboard is not cleared;
  - on Wayland, clearing may fail while the window is not focused; the value
    disappears anyway when the app closes.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import QMimeData, QObject, QTimer, Signal
from PySide6.QtGui import QGuiApplication

CLEAR_AFTER_SECONDS = 30

# Windows clipboard formats honoured by the clipboard history and cloud sync.
# The "application/x-qt-windows-mime;value=" prefix makes Qt register the
# exact Windows format name.
_WINDOWS_HINTS = {
    "ExcludeClipboardContentFromMonitorProcessing": b"\x00",
    "CanIncludeInClipboardHistory": b"\x00\x00\x00\x00",  # DWORD 0
    "CanUploadToCloudClipboard": b"\x00\x00\x00\x00",  # DWORD 0
}


class ClipboardGuard(QObject):
    copied = Signal(int)  # seconds before automatic clearing
    cleared = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._value: str | None = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.clear_if_ours)

    def copy(self, text: str) -> None:
        mime = QMimeData()
        mime.setText(text)
        mime.setData("x-kde-passwordManagerHint", b"secret")
        if sys.platform == "win32":
            for name, value in _WINDOWS_HINTS.items():
                mime.setData(f'application/x-qt-windows-mime;value="{name}"', value)
        QGuiApplication.clipboard().setMimeData(mime)
        self._value = text
        self._timer.start(CLEAR_AFTER_SECONDS * 1000)
        self.copied.emit(CLEAR_AFTER_SECONDS)

    def clear_if_ours(self) -> None:
        self._timer.stop()
        if self._value is None:
            return
        clipboard = QGuiApplication.clipboard()
        if clipboard.text() == self._value:
            clipboard.clear()
        self._value = None
        self.cleared.emit()

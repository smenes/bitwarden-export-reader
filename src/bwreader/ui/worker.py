"""Decrypt in a background thread so the window stays responsive.

Argon2id with Bitwarden's largest settings can take several seconds and up
to 1 GiB of memory; doing it on the interface thread would freeze the window.
"""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal

from ..export_file import ExportError, ExportFile, decrypt_export


class DecryptThread(QThread):
    succeeded = Signal(str)  # the readable JSON text
    failed = Signal(str)  # an error code (see export_file.ExportError)

    def __init__(self, export: ExportFile, password: str, parent=None) -> None:
        super().__init__(parent)
        self._export = export
        self._password = password

    def run(self) -> None:
        try:
            text = decrypt_export(self._export, self._password)
        except ExportError as error:
            self.failed.emit(error.code)
        except Exception:  # noqa: BLE001 - never let a thread die silently
            self.failed.emit("unexpected")
        else:
            self.succeeded.emit(text)
        finally:
            self._password = ""  # drop our reference to the password

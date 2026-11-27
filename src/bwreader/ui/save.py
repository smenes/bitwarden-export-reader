"""'Save as readable file…': warn, choose a place, write directly.

The text is written straight to the chosen file: no temporary file, no
copy anywhere else. It is exactly the JSON that Bitwarden produced, so it
can be imported back into Bitwarden.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QWidget

from ..i18n import t
from . import dialogs


def save_readable_copy(parent: QWidget, text: str, source_path: str) -> None:
    if not dialogs.confirm(
        parent,
        t("save.warning_title"),
        t("save.warning_text"),
        t("save.warning_confirm"),
    ):
        return

    folder = str(Path(source_path).parent) if source_path else ""
    suggested = str(Path(folder) / t("save.default_name")) if folder else t("save.default_name")
    path, _ = QFileDialog.getSaveFileName(
        parent, t("save.dialog_title"), suggested, t("save.file_filter")
    )
    if not path:
        return
    if not path.lower().endswith(".json"):
        path += ".json"

    try:
        # newline="" keeps Bitwarden's line endings byte for byte.
        with open(path, "w", encoding="utf-8", newline="") as file:
            file.write(text)
    except OSError:
        dialogs.inform(parent, t("save.failed_title"), t("save.failed_text"), warning=True)
        return

    dialogs.inform(parent, t("save.done_title"), t("save.done_text", name=Path(path).name))

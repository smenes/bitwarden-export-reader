"""Screen 2: the opened vault.

Left: search, folder (or collection) filter, list grouped by item type.
Right: the selected item. Top: 'About this file', 'Save as readable file…'
and 'Close the file'.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import presenter
from ..clipboard import ClipboardGuard
from ..export_file import KIND_UNENCRYPTED, ExportFile
from ..i18n import t
from ..vault import Vault, as_list, as_text, fold, parse_vault
from . import dialogs
from .item_panel import ItemPanel
from .save import save_readable_copy
from .widgets import muted, plain_label

INDEX_ROLE = Qt.ItemDataRole.UserRole  # on an item row: its index in the vault
GROUP_ROLE = Qt.ItemDataRole.UserRole + 1  # on a category row: its group order

ALL, FAVORITES, NO_GROUP, GROUP = "all", "favorites", "none", "group"


class VaultPage(QWidget):
    closed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._text = ""
        self._path = ""
        self._was_unencrypted = False
        self._vault = Vault()
        self._search_texts: list[str] = []
        self._current: int | None = None
        self._open_categories: set[int] = set()  # categories the user unfolded

        self.clipboard = ClipboardGuard(self)
        self.clipboard.copied.connect(self._on_copied)
        self.clipboard.cleared.connect(self._on_clipboard_cleared)
        self._clipboard_status = ""

        # --- top bar ---
        self.file_label = muted(plain_label())
        self.about_button = QPushButton()
        self.about_button.setFlat(True)
        self.about_button.clicked.connect(self.show_about)
        self.save_button = QPushButton()
        self.save_button.clicked.connect(self.save)
        self.close_button = QPushButton()
        self.close_button.clicked.connect(self.close_vault)
        bar = QHBoxLayout()
        bar.addWidget(self.file_label, 1)
        bar.addWidget(self.about_button)
        bar.addWidget(self.save_button)
        bar.addWidget(self.close_button)

        self.notice = plain_label()
        self.notice.setStyleSheet(
            "padding: 6px; border-radius: 4px; background: palette(midlight);"
        )

        # --- left: search, filter, list ---
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumHeight(32)
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(150)
        self._search_timer.timeout.connect(self.rebuild_list)
        self.search.textChanged.connect(self._search_timer.start)
        QShortcut(QKeySequence.StandardKey.Find, self, activated=self.search.setFocus)

        self.filter_label = QLabel()
        self.filter_combo = QComboBox()
        self.filter_combo.currentIndexChanged.connect(self.rebuild_list)
        self.filter_label.setBuddy(self.filter_combo)
        filter_row = QHBoxLayout()
        filter_row.addWidget(self.filter_label)
        filter_row.addWidget(self.filter_combo, 1)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(12)
        # Categories start folded; one click on the name opens or closes them.
        self.tree.setExpandsOnDoubleClick(False)
        self.tree.itemClicked.connect(self._toggle_category)
        self.tree.itemExpanded.connect(self._remember_category)
        self.tree.itemCollapsed.connect(self._remember_category)
        self.tree.currentItemChanged.connect(self._on_selection)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(self.search)
        left_layout.addLayout(filter_row)
        left_layout.addWidget(self.tree, 1)

        # --- right: item details ---
        self.panel = ItemPanel()
        self.panel.copy_requested.connect(self.clipboard.copy)

        splitter = QSplitter()
        splitter.addWidget(left)
        splitter.addWidget(self.panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([340, 600])
        splitter.setChildrenCollapsible(False)

        # Clipboard messages. The main window shows this label in its bottom
        # bar, next to the language selector.
        self.status = muted(plain_label())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(bar)
        layout.addWidget(self.notice)
        layout.addWidget(splitter, 1)
        self.retranslate()

    # --- texts -----------------------------------------------------------
    def retranslate(self) -> None:
        self.about_button.setText(t("vault.about_file"))
        self.save_button.setText(t("vault.save_readable"))
        self.close_button.setText(t("vault.close_file"))
        self.notice.setText(t("vault.was_unencrypted"))
        self.notice.setVisible(self._was_unencrypted)
        self.file_label.setText(t("vault.file", name=Path(self._path).name) if self._path else "")
        self.search.setPlaceholderText(t("vault.search_placeholder"))
        self.filter_label.setText(
            t("vault.filter_collection")
            if self._vault.is_organization
            else t("vault.filter_folder")
        )
        self._fill_filter()
        self.rebuild_list()
        self._show_current()
        self.status.setText(self._clipboard_status)

    # --- opening and closing ---------------------------------------------
    def show_vault(self, export: ExportFile, text: str, path: str) -> None:
        self._text = text
        self._path = path
        self._was_unencrypted = export.kind == KIND_UNENCRYPTED
        self._vault = parse_vault(text)
        self._vault.items.sort(key=presenter.sort_key)
        self._search_texts = [presenter.search_text(i, self._vault) for i in self._vault.items]
        self._current = None
        self._open_categories = set()
        self.search.clear()
        self._clipboard_status = ""
        self.retranslate()
        self.search.setFocus()

    def close_vault(self) -> None:
        """Forget everything about the file and go back to screen 1."""
        self.clipboard.clear_if_ours()
        self._text = ""
        self._path = ""
        self._vault = Vault()
        self._search_texts = []
        self._current = None
        self._open_categories = set()
        self.tree.clear()
        self.panel.show_item(None)
        self._clipboard_status = ""
        self.status.setText("")
        self.closed.emit()

    # --- filter and list -------------------------------------------------
    def _fill_filter(self) -> None:
        previous = self.filter_combo.currentData()
        vault = self._vault
        groups = vault.collections if vault.is_organization else vault.folders

        self.filter_combo.blockSignals(True)
        self.filter_combo.clear()
        self.filter_combo.addItem(t("vault.filter_all"), (ALL, ""))
        self.filter_combo.addItem(t("vault.filter_favorites"), (FAVORITES, ""))
        for group_id, name in sorted(groups.items(), key=lambda g: fold(g[1])):
            self.filter_combo.addItem(name or t("item.no_name"), (GROUP, group_id))
        self.filter_combo.addItem(
            t("vault.filter_no_collection")
            if vault.is_organization
            else t("vault.filter_no_folder"),
            (NO_GROUP, ""),
        )
        index = self.filter_combo.findData(previous) if previous else 0
        self.filter_combo.setCurrentIndex(max(index, 0))
        self.filter_combo.blockSignals(False)

    def _matches_filter(self, item: dict) -> bool:
        kind, group_id = self.filter_combo.currentData() or (ALL, "")
        if kind == FAVORITES:
            return item.get("favorite") is True
        if self._vault.is_organization:
            ids = [as_text(i) for i in as_list(item.get("collectionIds"))]
            if kind == GROUP:
                return group_id in ids
            if kind == NO_GROUP:
                return not any(i in self._vault.collections for i in ids)
        else:
            folder = as_text(item.get("folderId"))
            if kind == GROUP:
                return folder == group_id
            if kind == NO_GROUP:
                return folder not in self._vault.folders
        return True

    def rebuild_list(self) -> None:
        query = fold(self.search.text().strip())
        groups: dict[int, list[int]] = {}
        for index, item in enumerate(self._vault.items):
            if query and query not in self._search_texts[index]:
                continue
            if not self._matches_filter(item):
                continue
            groups.setdefault(presenter.group_order(item), []).append(index)

        self.tree.blockSignals(True)
        self.tree.clear()
        selected = None
        for order in sorted(groups):
            indexes = groups[order]
            first = self._vault.items[indexes[0]]
            header = QTreeWidgetItem(
                [
                    t(
                        "vault.group",
                        name=presenter.type_label(first, plural=True),
                        count=len(indexes),
                    )
                ]
            )
            header.setFlags(Qt.ItemFlag.ItemIsEnabled)
            header.setData(0, GROUP_ROLE, order)
            font = QFont(self.tree.font())
            font.setBold(True)
            header.setFont(0, font)
            self.tree.addTopLevelItem(header)
            holds_selection = False
            for index in indexes:
                entry = QTreeWidgetItem([self._list_text(self._vault.items[index])])
                entry.setData(0, INDEX_ROLE, index)
                header.addChild(entry)
                if index == self._current:
                    selected = entry
                    holds_selection = True
            # While searching, show the matches; otherwise keep what the user chose.
            header.setExpanded(bool(query) or order in self._open_categories or holds_selection)
        if not groups and self._vault.items:
            empty = QTreeWidgetItem([t("vault.no_results")])
            empty.setFlags(Qt.ItemFlag.NoItemFlags)
            self.tree.addTopLevelItem(empty)
        if selected is not None:
            self.tree.setCurrentItem(selected)
        else:
            self._current = None
        self.tree.blockSignals(False)
        self._show_current()

    def _toggle_category(self, item: QTreeWidgetItem, _column: int = 0) -> None:
        if item.data(0, GROUP_ROLE) is not None:
            item.setExpanded(not item.isExpanded())

    def _remember_category(self, item: QTreeWidgetItem) -> None:
        order = item.data(0, GROUP_ROLE)
        if order is None or self.search.text().strip():
            return  # opened by a search, not by the user
        if item.isExpanded():
            self._open_categories.add(order)
        else:
            self._open_categories.discard(order)

    @staticmethod
    def _list_text(item: dict) -> str:
        text = presenter.display_name(item)
        if item.get("favorite") is True:
            text = "★ " + text
        if presenter.is_archived(item):
            text += "  (" + t("badge.archived") + ")"
        return text

    def _on_selection(self, current: QTreeWidgetItem | None, _previous=None) -> None:
        index = current.data(0, INDEX_ROLE) if current is not None else None
        self._current = index if isinstance(index, int) else None
        self._show_current()

    def _show_current(self) -> None:
        if self._current is None or self._current >= len(self._vault.items):
            self.panel.show_item(None)
            return
        self.panel.show_item(presenter.present(self._vault.items[self._current], self._vault))

    # --- clipboard -------------------------------------------------------
    def _on_copied(self, seconds: int) -> None:
        self._clipboard_status = t("vault.copied", seconds=seconds)
        self.status.setText(self._clipboard_status)

    def _on_clipboard_cleared(self) -> None:
        self._clipboard_status = t("vault.clipboard_cleared")
        self.status.setText(self._clipboard_status)

    # --- actions ---------------------------------------------------------
    def save(self) -> None:
        save_readable_copy(self, self._text, self._path)

    def show_about(self) -> None:
        vault = self._vault
        if vault.is_organization:
            text = t("about.organization", items=len(vault.items), groups=len(vault.collections))
        else:
            text = t("about.individual", items=len(vault.items), groups=len(vault.folders))
        if vault.skipped:
            text += "\n\n" + t("about.skipped", count=vault.skipped)
        text += "\n\n" + t("about.not_included")
        dialogs.inform(self, t("about.title"), text)

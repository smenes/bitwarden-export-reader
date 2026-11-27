"""Right side of the vault screen: everything about the selected item."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QGridLayout, QScrollArea, QVBoxLayout, QWidget

from ..i18n import t
from ..presenter import ItemView, Section
from .widgets import Collapsible, TotpWidget, ValueWidget, muted, plain_label


class ItemPanel(QScrollArea):
    copy_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._details_expanded = False
        self.show_item(None)

    def show_item(self, view: ItemView | None) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 8, 16, 16)
        layout.setSpacing(10)

        if view is None:
            hint = plain_label(t("vault.select_item"))
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            muted(hint)
            layout.addStretch(1)
            layout.addWidget(hint)
            layout.addStretch(2)
            self.setWidget(page)
            return

        title = plain_label(view.title, selectable=True)
        font = QFont(title.font())
        font.setPointSizeF(font.pointSizeF() * 1.5)
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)

        subtitle = plain_label(" · ".join([view.subtitle, *view.badges]))
        muted(subtitle)
        layout.addWidget(subtitle)

        for section in view.sections:
            layout.addWidget(self._section(section))

        if view.details:
            content = QWidget()
            content_layout = QVBoxLayout(content)
            content_layout.setContentsMargins(0, 0, 0, 0)
            for section in view.details:
                content_layout.addWidget(self._section(section))
            more = Collapsible(t("item.more_details"), content, self._details_expanded)
            more.toggled.connect(self._remember_details)
            layout.addWidget(more)

        layout.addStretch(1)
        self.setWidget(page)

    def _remember_details(self, expanded: bool) -> None:
        self._details_expanded = expanded

    def _section(self, section: Section) -> QWidget:
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 8, 0, 0)
        if section.title:
            heading = plain_label(section.title)
            font = QFont(heading.font())
            font.setBold(True)
            heading.setFont(font)
            layout.addWidget(heading)

        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(1, 1)
        for row_index, row in enumerate(section.rows):
            label = plain_label(row.label)
            label.setMinimumWidth(140)
            label.setMaximumWidth(220)
            muted(label)  # the value stands out, the label is grey
            grid.addWidget(label, row_index, 0, Qt.AlignmentFlag.AlignTop)

            if row.totp is not None:
                value = TotpWidget(row.totp)
            else:
                value = ValueWidget(row.value, row.sensitive, row.copyable)
            value.copy_requested.connect(self.copy_requested)
            grid.addWidget(value, row_index, 1)
        layout.addLayout(grid)
        return box

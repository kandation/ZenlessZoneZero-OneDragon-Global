from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QWidget


class HorizontalSettingCardGroup(QWidget):
    """Horizontal layout setting card group, used to display multiple setting cards in one row."""

    def __init__(
        self,
        cards: list[QWidget] | None = None,
        spacing: int = 2,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent=parent)

        # See code.
        self.h_layout = QHBoxLayout(self)
        self.h_layout.setContentsMargins(0, 0, 0, 0)
        self.h_layout.setSpacing(spacing)
        self.h_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # ，
        self.setFixedHeight(50)

        # See code.
        if cards:
            for card in cards:
                self.add_card(card)

    def add_card(self, card: QWidget) -> None:
        """Add a setting card to the layout"""
        card.setParent(self)
        # See code.
        self.h_layout.addWidget(card, 1, Qt.AlignmentFlag.AlignTop)

    def add_cards(self, cards: list[QWidget]) -> None:
        """Add multiple setting cards"""
        for card in cards:
            self.add_card(card)

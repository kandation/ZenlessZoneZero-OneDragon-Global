from __future__ import annotations

from typing import ClassVar

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QVBoxLayout, QWidget
from qfluentwidgets import (
    FlyoutViewBase,
    SettingCard,
    TeachingTipTailPosition,
)

from one_dragon_qt.utils.layout_utils import Margins
from one_dragon_qt.widgets.teaching_tip import TeachingTip


class AppSettingFlyout(FlyoutViewBase):
    """
    Base class for app configuration flyout.

    Subclasses must implement:
    - ``_setup_ui(layout)``: Add widgets to the QVBoxLayout.
    - ``init_config()``: Read configuration and initialize widget values.

    The base class provides ``self.card_margins`` for subclasses to use when creating SettingCard,
    and automatically removes all borders and backgrounds from SettingCards.
    """

    _current_tip: ClassVar[TeachingTip | None] = None

    def __init__(self, ctx, group_id: str, parent=None):
        FlyoutViewBase.__init__(self, parent)
        self.ctx = ctx
        self.group_id = group_id
        self.card_margins = Margins(8, 4, 0, 8)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        self._setup_ui(layout)

        # SettingCard  flyout
        for card in self.findChildren(SettingCard):
            card.paintEvent = lambda _e: None

    def backgroundColor(self) -> QColor:
        return QColor(0, 0, 0, 0)

    def borderColor(self) -> QColor:
        return QColor(0, 0, 0, 0)

    # ----------  ----------

    def _setup_ui(self, layout: QVBoxLayout) -> None:
        raise NotImplementedError

    def init_config(self) -> None:
        raise NotImplementedError

    # ----------  ----------

    @classmethod
    def show_flyout(
        cls,
        ctx,
        group_id: str,
        target: QWidget,
        parent: QWidget | None = None,
    ) -> TeachingTip:
        """Show the configuration flyout, preventing duplicate popups."""
        # ，
        prev = AppSettingFlyout._current_tip
        if prev is not None:
            try:
                if prev.isVisible():
                    prev.close()
            except RuntimeError:
                pass
            AppSettingFlyout._current_tip = None

        content_view = cls(ctx, group_id, parent)
        content_view.init_config()

        tip = TeachingTip.make(
            view=content_view,
            target=target,
            duration=-1,
            tailPosition=TeachingTipTailPosition.RIGHT,
            parent=parent,
        )

        AppSettingFlyout._current_tip = tip
        tip.destroyed.connect(lambda: setattr(AppSettingFlyout, '_current_tip', None))
        return tip

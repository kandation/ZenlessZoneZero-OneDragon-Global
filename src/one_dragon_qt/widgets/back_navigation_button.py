from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter
from qfluentwidgets import FluentIcon, FluentIconBase, drawIcon, themeColor

from one_dragon.utils.i18_utils import gt
from one_dragon_qt.widgets.navigation_button import NavigationToggleButton


class BackNavigationButton(NavigationToggleButton):
    """Navigation bar back button. Compact size, normally disabled appearance, accent color background + white icon when active."""

    def __init__(self, on_click, parent=None) -> None:
        super().__init__(
            object_name='back_nav_btn',
            text='',
            icon_off=FluentIcon.RETURN,
            icon_on=FluentIcon.RETURN,
            tooltip_off=gt('lng_ui_k_back_nav'),
            tooltip_on=gt('lng_ui_k_back_nav'),
            on_click=on_click,
            parent=parent,
        )
        self._isSelectedTextVisible = False
        self.setFixedSize(64, 36)

    def _drawBackground(self, painter: QPainter) -> None:
        if self._active:
            # See code.
            painter.setBrush(themeColor())
            painter.drawRoundedRect(self.rect(), 5, 5)
            # /（ PrimaryPushButton）
            if self.isPressed:
                painter.setBrush(QColor(0, 0, 0, 30))
                painter.drawRoundedRect(self.rect(), 5, 5)
            elif self.isEnter:
                painter.setBrush(QColor(255, 255, 255, 30))
                painter.drawRoundedRect(self.rect(), 5, 5)
        # active ，

    def _drawIcon(self, painter: QPainter) -> None:
        if not self._active:
            painter.setOpacity(0.4)

        # （）
        icon_size = 20
        x = (self.width() - icon_size) / 2
        y = (self.height() - icon_size) / 2
        rect = QRectF(x, y, icon_size, icon_size)

        icon = self._icon
        if self._active:
            # active:  on
            if isinstance(icon, FluentIconBase):
                icon.render(painter, rect, fill='white')
            else:
                drawIcon(icon, painter, rect)
        else:
            drawIcon(icon, painter, rect)

    def _drawText(self, painter: QPainter) -> None:
        pass

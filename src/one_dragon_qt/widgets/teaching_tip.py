from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QPropertyAnimation, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QMouseEvent, QPainter
from PySide6.QtWidgets import QApplication, QHBoxLayout, QScrollArea
from qfluentwidgets import TeachingTip as qtTeachingTip
from qfluentwidgets import TeachingTipTailPosition, isDarkTheme
from qfluentwidgets.components.widgets.teaching_tip import (
    TeachingTipManager,
    TeachTipBubble,
)


class ThemedBubble(TeachTipBubble):
    """paintEvent to match project theme color for TeachTipBubble."""

    def paintEvent(self, e) -> None:
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing)
        if isDarkTheme():
            painter.setBrush(QColor(35, 39, 46))
            painter.setPen(QColor(78, 78, 78))
        else:
            painter.setBrush(QColor(248, 248, 248))
            painter.setPen(QColor(0, 0, 0, 17))
        self.manager.draw(self, painter)


class TeachingTip(qtTeachingTip):
    """
    Enhanced TeachingTip:

    1. Click triangle / transparent margin area to close
    2. Click external area to close (detected via QApplication event filter)
    3. Follow parent window when Alt+Tab switching (Qt.Tool feature)
    4. Bubble background color matches project theme (replaces qfluentwidgets hardcoded #282828)
    """

    def __init__(self, view, target, duration=1000,
                 tailPosition=TeachingTipTailPosition.BOTTOM, parent=None, isDeleteOnClose=True):
        # qtTeachingTip.__init__， ThemedBubble  TeachTipBubble
        super(qtTeachingTip, self).__init__(parent=parent)
        self.target = target
        self.duration = duration
        self.isDeleteOnClose = isDeleteOnClose
        self.manager = TeachingTipManager.make(tailPosition)

        self.hBoxLayout = QHBoxLayout(self)
        self.opacityAni = QPropertyAnimation(self, b'windowOpacity', self)

        self.bubble = ThemedBubble(view, tailPosition, self)

        self.hBoxLayout.setContentsMargins(15, 8, 15, 20)
        self.hBoxLayout.addWidget(self.bubble)
        self.setShadowEffect()

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)

        if parent and parent.window():
            parent.window().installEventFilter(self)

    def _view_rect_in_tip(self) -> QRect:
        """Map the rectangle of view (content area) to the tip coordinate system."""
        view = self.view
        top_left = view.mapTo(self, view.rect().topLeft())
        return QRect(top_left, view.rect().size())

    def _bubble_global_rect(self) -> QRect:
        """Map the rectangle of bubble (bubble content area) to the global coordinate system."""
        bubble = self.bubble
        top_left = bubble.mapToGlobal(bubble.rect().topLeft())
        return QRect(top_left, bubble.rect().size())

    def showEvent(self, e) -> None:
        super().showEvent(e)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
        self._target_global_pos = self.target.mapToGlobal(QPoint(0, 0))

    def _follow_target(self) -> None:
        """Follow target when its position changes; close when scrolled out of visible area."""
        try:
            if not self._target_visible():
                self.close()
                return
            current = self.target.mapToGlobal(QPoint(0, 0))
            if current != self._target_global_pos:
                delta = current - self._target_global_pos
                self.move(self.pos() + delta)
                self._target_global_pos = current
        except RuntimeError:
            self.close()

    def _target_visible(self) -> bool:
        """Check if target is within the visible area of its parent QScrollArea."""
        parent = self.target.parentWidget()
        while parent is not None:
            if isinstance(parent, QScrollArea):
                viewport = parent.viewport()
                target_rect = self.target.rect()
                # target  viewport
                mapped_tl = self.target.mapTo(viewport, target_rect.topLeft())
                mapped_br = self.target.mapTo(viewport, target_rect.bottomRight())
                mapped_rect = QRect(mapped_tl, mapped_br)
                return viewport.rect().intersects(mapped_rect)
            parent = parent.parentWidget()
        return True

    def resizeEvent(self, event) -> None:
        """When width changes, reposition using actual width to correct offset caused by sizeHint != width."""
        super().resizeEvent(event)
        if not self.isVisible() or not hasattr(self, 'target'):
            return
        target_left = self.target.mapToGlobal(self.target.rect().topLeft()).x()
        m = self.layout().contentsMargins()
        desired_x = target_left - self.width() + m.right()
        if self.x() != desired_x:
            self.move(desired_x, self.y())

    def closeEvent(self, e) -> None:
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)
        super().closeEvent(e)

    def mousePressEvent(self, event) -> None:
        if not self._view_rect_in_tip().contains(event.position().toPoint()):
            self.close()
            return
        super().mousePressEvent(event)

    def eventFilter(self, obj, e: QEvent):
        if e.type() == QEvent.Type.MouseButtonPress and isinstance(e, QMouseEvent):
            # ComboBox
            if QApplication.activePopupWidget() is not None:
                return super().eventFilter(obj, e)
            global_pos = e.globalPosition().toPoint()
            if not self._bubble_global_rect().contains(global_pos):
                self.close()
        elif e.type() == QEvent.Type.Wheel:
            # Wheel  scroll area ，
            QTimer.singleShot(0, self._follow_target)
        return super().eventFilter(obj, e)

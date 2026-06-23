"""
Draggable list component

Supports swapping element positions in the list via drag and drop.
Conforms to Microsoft Fluent Design guidelines.

⚠️ Important usage restriction:
    This component uses QGraphicsOpacityEffect for transparency animation during drag.
    Cannot be used in MessageBoxBase, MaskDialogBase, or other dialogs that already use QGraphicsEffect.

    Why this restriction?
    -------------------
    QGraphicsEffect creates additional off-screen rendering layers. When a dialog container already uses QGraphicsDropShadowEffect
    or QGraphicsOpacityEffect, using QGraphicsOpacityEffect on child components creates nested effects,
    causing coordinate calculation deviations in Qt's graphics system, leading to offset issues between visual and interaction positions.

    Recommended usage:
    ---------
    - ✅ Use in normal windows (QMainWindow, QWidget): perfect transparency animation
    - ✅ Use in MessageBoxBase without dragging: normal display, no offset
    - ⚠️ Dragging in MessageBoxBase: possible position offset, but functionality still works

    Technical implementation:
    ---------
    This component adopts a lazy creation strategy: QGraphicsOpacityEffect is not created in __init__,
    but only when fade_out()/fade_in() is called for the first time. This ensures no offset on initial display
    in MessageBoxBase; offset may only occur during dragging.
"""

from typing import Any, Optional

from PySide6.QtCore import (
    QEasingCurve,
    QMimeData,
    QPoint,
    QPropertyAnimation,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QDrag, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import Theme, qconfig


# Fluent Design
class FluentDesignConst:
    """Fluent Design"""
    ACCENT_COLOR = "#0078d4"
    INDICATOR_HEIGHT = 3
    INDICATOR_OFFSET = 1  # See code.
    DRAG_OPACITY = 0.3
    NORMAL_OPACITY = 1.0
    DRAG_PREVIEW_OPACITY = 0.9
    ANIMATION_DURATION = 150  # ms
    DRAG_THRESHOLD = 10  # pixels
    SHADOW_RADIUS = 8
    SHADOW_OFFSET = 2  # See code.
    LAYOUT_SPACING = 4
    ITEM_MARGIN = 8

    # See code.
    SCROLL_MARGIN = 40  # （）
    SCROLL_STEP = 15  # See code.
    SCROLL_INTERVAL = 30  # （）

    # See code.
    @staticmethod
    def get_shadow_color() -> QColor:
        """
        Get shadow color based on current theme

        Fluent Design guidelines:
        - Light theme: use dark shadow (black)
        - Dark theme: use light shadow (white)

        Returns:
            Shadow color suitable for current theme
        """
        if qconfig.theme == Theme.DARK:
            # ：
            return QColor(255, 255, 255, 50)
        else:
            # ：
            return QColor(0, 0, 0, 30)


class FluentDropIndicator(QFrame):
    """
    Fluent Design style drop indicator

    Displays as a blue indicator line with rounded corners, conforming to Fluent Design guidelines.
    """

    def __init__(self, parent=None):
        """
        Fluent Design 

        Args:
            parent:
        """
        super().__init__(parent=parent)

        # Fluent Design
        self._accent_color = QColor(FluentDesignConst.ACCENT_COLOR)

        # See code.
        self.setFixedHeight(FluentDesignConst.INDICATOR_HEIGHT)
        self.setAutoFillBackground(True)

        # See code.
        self._update_stylesheet()

        # See code.
        self.hide()

    def _update_stylesheet(self):
        """Fluent Design"""
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {self._accent_color.name()};
                border: none;
                border-radius: 1px;
            }}
        """)


class DraggableListItem(QWidget):
    """
    Draggable list item

    Each list item is a draggable component displaying custom content.
    Conforms to Fluent Design guidelines with smooth animations and visual feedback.

    ⚠️ Usage restriction:
        Do not trigger drag operations in MessageBoxBase, MaskDialogBase, or other dialogs that already use QGraphicsEffect,
        otherwise visual and interaction positions may be offset.
        If only displaying in the dialog without dragging, there is no problem.
    """

    def __init__(self, data: Any, index: int, content_widget: QWidget, parent=None,
                 enable_opacity_effect: bool = False):
        """
        Initialize a draggable list item

        Args:
            data: data associated with the list item
            index: index of the list item
            content_widget: widget displaying the content
            parent: parent widget
            enable_opacity_effect: whether to enable opacity effect (default False)
                Disabled by default; only enabled when added via DraggableList

        Note:
            Default is False because a standalone ListItem should not have drag animation.
            When added via DraggableList.add_list_item(), this setting is updated automatically.
        """
        QWidget.__init__(self, parent=parent)
        self.data = data
        self.index = index
        self.content_widget = content_widget
        self._is_hidden_for_drag = False  # See code.
        self._enable_opacity_effect = enable_opacity_effect  # See code.

        # （ MessageBoxBase ）
        # （fade_out/fade_in ） effect
        self._opacity_effect: QGraphicsOpacityEffect | None = None
        self._opacity_animation: QPropertyAnimation | None = None

        # See code.
        self._drag_start_position = QPoint()

        # See code.
        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            FluentDesignConst.ITEM_MARGIN,
            FluentDesignConst.ITEM_MARGIN,
            FluentDesignConst.ITEM_MARGIN,
            FluentDesignConst.ITEM_MARGIN
        )
        layout.addWidget(self.content_widget)

    def update_item(self, data: Any, index: int) -> None:
        """
        :param data: 
        :param index:
        """
        self.data = data
        self.index = index
        self.after_update_item()

    def after_update_item(self) -> None:
        """
        Hook function after update, subclasses can override for specific logic
        """
        pass

    def _ensure_opacity_effect(self) -> None:
        """
        Ensure QGraphicsOpacityEffect is created (lazy creation)

        Only created when animation is needed, to avoid initial offset in MessageBoxBase and similar environments.
        Effect is created on first call to fade_out/fade_in.
        """
        if self._opacity_effect is None:
            self._opacity_effect = QGraphicsOpacityEffect(self)
            self._opacity_effect.setOpacity(FluentDesignConst.NORMAL_OPACITY)
            self.setGraphicsEffect(self._opacity_effect)

            # （）
            self._opacity_animation = QPropertyAnimation(self._opacity_effect, b"opacity")
            self._opacity_animation.setParent(self)
            self._opacity_animation.setDuration(FluentDesignConst.ANIMATION_DURATION)
            self._opacity_animation.setEasingCurve(QEasingCurve.Type.InOutQuad)

    def fade_out(self):
        """- Fluent Design"""
        if not self._enable_opacity_effect:
            return  # See code.
        self._ensure_opacity_effect()
        if self._opacity_animation is None or self._opacity_effect is None:
            return
        self._opacity_animation.stop()
        current_opacity = self._opacity_effect.opacity()
        self._opacity_animation.setStartValue(current_opacity)
        self._opacity_animation.setEndValue(FluentDesignConst.DRAG_OPACITY)
        self._opacity_animation.start()

    def fade_in(self):
        """- Fluent Design"""
        if not self._enable_opacity_effect:
            return  # See code.
        self._ensure_opacity_effect()
        if self._opacity_animation is None or self._opacity_effect is None:
            return
        self._opacity_animation.stop()
        current_opacity = self._opacity_effect.opacity()
        self._opacity_animation.setStartValue(current_opacity)
        self._opacity_animation.setEndValue(FluentDesignConst.NORMAL_OPACITY)
        self._opacity_animation.start()

    def set_opacity(self, value: float):
        """
        Set opacity directly (without animation)

        Args:
            value: transparency value (0.0 - 1.0)
        """
        if not self._enable_opacity_effect:
            return  # See code.
        self._ensure_opacity_effect()
        if self._opacity_effect is None:
            return
        # （）
        if self._opacity_animation is not None:
            self._opacity_animation.stop()
        self._opacity_effect.setOpacity(value)

    def create_drag_pixmap(self) -> QPixmap:
        """
        Fluent Design 

        Returns:
        """
        # See code.
        pixmap = self.grab()

        # pixmap， pixmap  devicePixelRatio  DPI
        result = QPixmap(pixmap.size())
        result.setDevicePixelRatio(pixmap.devicePixelRatio())
        result.fill(Qt.GlobalColor.transparent)

        painter = QPainter(result)

        # ，
        painter.setOpacity(FluentDesignConst.DRAG_PREVIEW_OPACITY)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()

        return result

    def mousePressEvent(self, event):
        """Mouse press event"""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_position = event.pos()
            # ，
            self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseMoveEvent(self, event):
        """Mouse move event - start drag"""
        if not (event.buttons() & Qt.MouseButton.LeftButton):
            super().mouseMoveEvent(event)
            return

        # Fluent Design ：
        if (event.pos() - self._drag_start_position).manhattanLength() < FluentDesignConst.DRAG_THRESHOLD:
            super().mouseMoveEvent(event)
            return

        # See code.
        drag = QDrag(self)
        mime_data = QMimeData()

        # MIME （）
        mime_data.setData("application/x-draggablelist-index", str(self.index).encode())
        drag.setMimeData(mime_data)

        # Fluent Design
        drag.setPixmap(self.create_drag_pixmap())
        drag.setHotSpot(self._drag_start_position)

        # See code.
        drag.exec(Qt.DropAction.MoveAction)

        # See code.
        self.setCursor(Qt.CursorShape.ArrowCursor)

        # See code.
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """Mouse release event"""
        if event.button() == Qt.MouseButton.LeftButton:
            # See code.
            self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseReleaseEvent(event)

    def enterEvent(self, event):
        """Mouse enter event"""
        # ，
        super().enterEvent(event)

    def leaveEvent(self, event):
        """Mouse leave event"""
        # See code.
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().leaveEvent(event)


class DraggableList(QWidget):
    """
    List of draggable elements

    Supports swapping element positions in the list via drag and drop.
    The specific content of list rows can be customized by the user.
    Conforms to Microsoft Fluent Design guidelines.

    Usage:
        # Create list
        drag_list = DraggableList()

        # Add items (pass data and custom content widget)
        for i, item in enumerate(items):
            content_widget = QLabel(f"Item {item}")
            drag_list.add_item(item, content_widget)

        # Listen for order changes
        drag_list.order_changed.connect(on_order_changed)

        # Get current ordered data list
        current_data = drag_list.get_data_list()
    """

    # ，
    order_changed = Signal(list)

    def __init__(self, parent=None, enable_opacity_effect: bool = True):
        """
        Initialize the draggable list

        Args:
            parent: parent widget
            enable_opacity_effect: whether to enable drag opacity effect (default True)
                Recommended to set to False in MessageBoxBase etc. to avoid position offset
                This setting applies to all list items
        """
        QWidget.__init__(self, parent=parent)

        # See code.
        self._enable_opacity_effect = enable_opacity_effect

        # See code.
        self._items: list[DraggableListItem] = []

        # See code.
        self._layout = QVBoxLayout(self)
        self._layout.setSpacing(FluentDesignConst.LAYOUT_SPACING)
        self._layout.setContentsMargins(0, 0, 16, 16)  # 16，16

        # Fluent Design
        self._drop_indicator = FluentDropIndicator(self)

        # See code.
        self._dragging_item: DraggableListItem | None = None

        # See code.
        self._scroll_timer = QTimer(self)
        self._scroll_timer.timeout.connect(self._on_auto_scroll)
        self._scroll_direction = 0  # -1: , 0: , 1:

        # See code.
        self.setAcceptDrops(True)

    def add_item(self, data: Any, content_widget: QWidget) -> None:
        """
        Args:
            data: 
            content_widget: 

        Note:
             DraggableList  enable_opacity_effect
        """
        index = len(self._items)
        item = DraggableListItem(data, index, content_widget, parent=self,
                                enable_opacity_effect=self._enable_opacity_effect)
        self._items.append(item)
        self._layout.addWidget(item)

    def add_list_item(self, item: DraggableListItem) -> None:
        """
        DraggableListItem

        Args:
            item:  DraggableListItem 

        Note:
             item  DraggableList
        """
        index = len(self._items)
        item.index = index
        item.setParent(self)
        # item  list
        item._enable_opacity_effect = self._enable_opacity_effect
        self._items.append(item)
        self._layout.addWidget(item)

    def insert_item(self, position: int, data: Any, content_widget: QWidget) -> None:
        """
        Insert a list item at the specified position

        Args:
            position: insertion index
            data: data associated with the list item
            content_widget: widget for displaying content

        Raises:
            IndexError: when position is out of range

        Note:
            Opacity effect is uniformly controlled by DraggableList's enable_opacity_effect parameter
        """
        if position < 0 or position > len(self._items):
            raise IndexError(f"位置 {position} 超出范围")

        item = DraggableListItem(data, position, content_widget, parent=self,
                                enable_opacity_effect=self._enable_opacity_effect)
        self._items.insert(position, item)
        self._layout.insertWidget(position, item)

        # See code.
        self._update_indices()

    def remove_item(self, position: int) -> None:
        """
        Remove the list item at the specified position

        Args:
            position: index to remove

        Raises:
            IndexError: when position is out of range
        """
        if position < 0 or position >= len(self._items):
            raise IndexError(f"位置 {position} 超出范围")

        item = self._items.pop(position)
        self._layout.removeWidget(item)
        item.deleteLater()

        # See code.
        self._update_indices()

    def clear(self) -> None:
        """
        Clear all list items

        Also reset drag state and stop auto-scrolling.
        """
        # （）
        self._scroll_direction = 0
        if self._scroll_timer.isActive():
            self._scroll_timer.stop()

        # See code.
        for item in self._items:
            self._layout.removeWidget(item)
            item.deleteLater()
        self._items.clear()

        # See code.
        self._drop_indicator.hide()
        self._dragging_item = None

    def get_data_list(self) -> list[Any]:
        """
        Get the data list in current order

        Returns:
            list of data in current order
        """
        return [item.data for item in self._items]

    def get_item_count(self) -> int:
        """
        Get the number of list items

        Returns:
            number of list items
        """
        return len(self._items)

    def _update_indices(self) -> None:
        """Update indices of all list items"""
        for index, item in enumerate(self._items):
            item.index = index

    def _find_scroll_area_parent(self) -> Optional[QScrollArea]:
        """
        Find the parent scroll area

        Returns:
            QScrollArea object found, or None if not found
        """
        parent = self.parent()
        while parent:
            # viewport （QScrollArea ）
            if hasattr(parent, 'viewport') and hasattr(parent, 'verticalScrollBar'):
                return parent
            parent = parent.parent()
        return None

    def _handle_auto_scroll(self, pos: QPoint, scroll_area: QScrollArea) -> None:
        """
        Args:
            pos: 
            scroll_area:
        """
        # See code.
        viewport = scroll_area.viewport()
        viewport_height = viewport.height()

        # See code.
        global_pos = self.mapToGlobal(pos)
        viewport_pos = viewport.mapFromGlobal(global_pos)

        # See code.
        margin = FluentDesignConst.SCROLL_MARGIN

        if viewport_pos.y() < margin:
            # ，
            self._scroll_direction = -1
            if not self._scroll_timer.isActive():
                self._scroll_timer.start(FluentDesignConst.SCROLL_INTERVAL)
        elif viewport_pos.y() > viewport_height - margin:
            # ，
            self._scroll_direction = 1
            if not self._scroll_timer.isActive():
                self._scroll_timer.start(FluentDesignConst.SCROLL_INTERVAL)
        else:
            # ，
            self._scroll_direction = 0
            if self._scroll_timer.isActive():
                self._scroll_timer.stop()

    def _on_auto_scroll(self) -> None:
        """
        Auto-scroll timer callback

        Performs the actual scroll operation
        """
        if self._scroll_direction == 0:
            return

        scroll_area = self._find_scroll_area_parent()
        if not scroll_area:
            self._scroll_timer.stop()
            return

        scroll_bar = scroll_area.verticalScrollBar()
        step = FluentDesignConst.SCROLL_STEP

        if self._scroll_direction == -1:
            # （）
            if scroll_bar.value() > 0:
                new_value = scroll_bar.value() - step
                scroll_bar.setValue(max(0, new_value))
            else:
                # ，
                self._scroll_timer.stop()
        else:
            # （）
            if scroll_bar.value() < scroll_bar.maximum():
                new_value = scroll_bar.value() + step
                scroll_bar.setValue(min(scroll_bar.maximum(), new_value))
            else:
                # ，
                self._scroll_timer.stop()

    def _accept_drag_event(self, event) -> bool:
        """
        Args:
            event: 

        Returns:
        """
        # MIME
        return event.mimeData().hasFormat("application/x-draggablelist-index")

    def dragEnterEvent(self, event):
        """
        Drag enter event

        Save reference to the dragged item and fade out
        """
        if not self._accept_drag_event(event):
            return

        # MIME
        data = event.mimeData().data("application/x-draggablelist-index")
        if data.isEmpty():
            return

        try:
            from_index = int(data.data().decode())
        except (ValueError, UnicodeDecodeError):
            return

        # （）
        if 0 <= from_index < len(self._items):
            self._dragging_item = self._items[from_index]
            self._dragging_item.fade_out()
            self._dragging_item._is_hidden_for_drag = True
        else:
            self._dragging_item = None

        event.acceptProposedAction()

    def dragMoveEvent(self, event):
        """
        Drag move event

        Update position indicator and handle auto-scroll
        """
        if not self._accept_drag_event(event):
            return

        # See code.
        scroll_area = self._find_scroll_area_parent()
        if scroll_area:
            self._handle_auto_scroll(event.pos(), scroll_area)

        # See code.
        to_index = self._find_drop_position(event.pos())

        # See code.
        self._update_drop_indicator(to_index)

        event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        """
        Drag leave event

        Stop auto-scroll and restore state.

        Note:
            Qt's dragLeaveEvent inherently indicates the mouse left the widget area.
            No extra check is needed (Qt6 event.position() is undefined in this event).
        """
        # See code.
        self._scroll_direction = 0
        if self._scroll_timer.isActive():
            self._scroll_timer.stop()

        # （Qt  dragLeaveEvent ）
        self._drop_indicator.hide()
        self._cleanup_drag_state()

        event.accept()

    def dropEvent(self, event):
        """
        Drop event - perform item swap
        """
        # See code.
        self._scroll_direction = 0
        if self._scroll_timer.isActive():
            self._scroll_timer.stop()

        if not self._accept_drag_event(event):
            self._cleanup_drag_state()
            return

        # See code.
        self._drop_indicator.hide()

        # See code.
        if self._dragging_item is None:
            event.acceptProposedAction()
            return

        # _items
        try:
            from_index = self._items.index(self._dragging_item)
        except ValueError:
            # ，
            self._cleanup_drag_state()
            event.acceptProposedAction()
            return

        # See code.
        to_index = self._find_drop_position(event.pos())

        if to_index == -1 or from_index == to_index:
            # ，
            self._cleanup_drag_state()
            event.acceptProposedAction()
            return

        # See code.
        self._swap_items(from_index, to_index)

        # Fluent Design:
        if self._dragging_item:
            self._dragging_item.set_opacity(FluentDesignConst.NORMAL_OPACITY)

        # See code.
        self._cleanup_drag_state()

        event.acceptProposedAction()

    def _find_drop_position(self, pos: QPoint) -> int:
        """
        Find the drop index based on mouse position

        Args:
            pos: mouse position

        Returns:
            index for drop position
            - 0 for empty list (insert at beginning/end)
            - -1 if no suitable position found
        """
        # ：（）
        if not self._items:
            return 0

        for i, item in enumerate(self._items):
            if item.geometry().contains(pos):
                # See code.
                if pos.y() < item.geometry().center().y():
                    return i
                else:
                    return i + 1
        return -1

    def _get_indicator_y_position(self, index: int) -> int:
        """
        Y 

        Args:
            index: 

        Returns:
             Y
        """
        if not self._items:
            return 0

        if index >= len(self._items):
            # See code.
            return self._items[-1].geometry().bottom()
        elif index == 0:
            # See code.
            return self._items[0].geometry().top()
        else:
            # See code.
            return self._items[index].geometry().top()

    def _swap_items(self, from_index: int, to_index: int) -> None:
        """
        Swap two list items

        Args:
            from_index: source index (valid [0, len(self._items)-1])
            to_index: target insertion position [0, len(self._items)]
                      len means insert at end
        """
        # See code.
        if not (0 <= from_index < len(self._items)):
            return
        if not (0 <= to_index <= len(self._items)):
            return

        # See code.
        item = self._items.pop(from_index)

        # See code.
        # ： to_index > from_index，，
        # to_index  len(self._items)，
        adjusted_to_index = to_index - 1 if to_index > from_index else to_index
        self._items.insert(adjusted_to_index, item)

        # See code.
        self._rebuild_layout()

        # See code.
        self._update_indices()

        # See code.
        self.order_changed.emit(self.get_data_list())

    def _rebuild_layout(self) -> None:
        """Rebuild layout"""
        # See code.
        while self._layout.count():
            child = self._layout.takeAt(0)
            if child.widget():
                # ，
                pass

        # See code.
        for item in self._items:
            self._layout.addWidget(item)

    def _update_drop_indicator(self, index: int) -> None:
        """
        Args:
            index:
        """
        if index == -1:
            self._drop_indicator.hide()
            return

        # See code.
        self._drop_indicator.show()
        self._drop_indicator.raise_()  # See code.

        # See code.
        y = self._get_indicator_y_position(index)

        # See code.
        self._drop_indicator.setGeometry(
            0,
            y - FluentDesignConst.INDICATOR_OFFSET,
            self.width(),
            FluentDesignConst.INDICATOR_HEIGHT
        )

    def _restore_opacity_all(self) -> None:
        """Restore opacity of all items"""
        for item in self._items:
            if item._is_hidden_for_drag:
                item.set_opacity(FluentDesignConst.NORMAL_OPACITY)
                item._is_hidden_for_drag = False

    def _cleanup_drag_state(self) -> None:
        """
        Clean up drag state

        Unified state cleanup logic for drag cancel, fail, or completion.
        """
        self._restore_opacity_all()
        if self._dragging_item:
            self._dragging_item._is_hidden_for_drag = False
            self._dragging_item = None

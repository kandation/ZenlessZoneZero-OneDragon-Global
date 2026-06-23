from typing import TYPE_CHECKING, Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    Action,
    BodyLabel,
    CaptionLabel,
    CheckableMenu,
    FlowLayout,
    FluentIcon,
    MenuAnimationType,
    TransparentToolButton,
)

from one_dragon.base.config.config_item import ConfigItem
from one_dragon_qt.services.styles_manager import OdQtStyleSheet
from one_dragon_qt.widgets.adapter_init_mixin import AdapterInitMixin

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget


class FluentTagLabel(QFrame):
    """Fluent-style tag widget, displaying selected items with close buttons"""

    close_clicked = Signal(object)  # ， value

    def __init__(self, text: str, value: object, parent: QWidget | None = None) -> None:
        """
        Args:
            text: 
            value: 
            parent:
        """
        super().__init__(parent)
        self._text = text
        self._value = value
        self._text_label = None  # ，
        self._setup_ui()
        self._apply_theme()

    def _setup_ui(self) -> None:
        """UI"""
        self.setFrameStyle(QFrame.Shape.NoFrame)
        self.setObjectName("fluentTag")

        # ：，
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 2, 6, 2)  # ，2px
        layout.setSpacing(6)

        # -  BodyLabel
        self._text_label = BodyLabel(text=self._text)
        self._text_label.setObjectName("tagTextLabel")

        # -  TransparentToolButton
        close_btn = TransparentToolButton(FluentIcon.CLOSE, None)
        close_btn.setFixedSize(14, 14)  # 18x18  14x14
        close_btn.setIconSize(
            close_btn.iconSize().scaled(10, 10, Qt.AspectRatioMode.KeepAspectRatio)
        )  # See code.
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setObjectName("tagCloseButton")
        close_btn.clicked.connect(lambda: self.close_clicked.emit(self._value))

        layout.addWidget(
            self._text_label, 0, Qt.AlignmentFlag.AlignVCenter
        )  # See code.
        layout.addWidget(
            close_btn, 0, Qt.AlignmentFlag.AlignVCenter
        )  # See code.

    def _apply_theme(self) -> None:
        """Apply theme style"""
        # qss ，
        OdQtStyleSheet.MULTI_SELECTION_COMBO_BOX.apply(self)

    def get_text_width(self) -> int:
        """
        Get the actual width of the label text (precisely calculated using QFontMetrics)

        Note:
        1. sizeHint() is not used because the stylesheet may not be fully applied when the label is first created,
           and sizeHint() calculates based on the default font, leading to inaccurate width.
        2. Uses the actual font of the BodyLabel widget for calculation, ensuring consistency with the rendering font,
           avoiding width deviations caused by hardcoded fonts.

        Returns:
            Total width of the label (pixels), including margins, text, spacing, and close button
        """
        # （）
        # ，
        actual_font = self._text_label.font()

        # QFontMetrics
        font_metrics = QFontMetrics(actual_font)
        text_width = font_metrics.horizontalAdvance(self._text)

        # = (8) +  + (6) + (14) + (4)
        total_width = 8 + text_width + 6 + 14 + 4

        return total_width


class FluentDropdownButton(QFrame):
    """Fluent-style dropdown button, displaying tags inside (automatic wrapping)"""

    clicked = Signal()  # See code.

    def __init__(
        self, placeholder_text: str = "请选择...", max_width: int = None, parent=None
    ) -> None:
        """
        Initialize the dropdown button

        Args:
            placeholder_text: placeholder text
            max_width: maximum width limit, None means no limit
            parent: parent widget
        """
        super().__init__(parent)
        self._placeholder_text = placeholder_text
        self._max_width = max_width
        self._tags: list[FluentTagLabel] = []
        self._setup_ui()
        self._apply_theme()

    def _setup_ui(self) -> None:
        """UI"""
        self.setFrameStyle(QFrame.Shape.NoFrame)
        self.setObjectName("fluentDropdown")
        self.setMinimumHeight(32)  # Fluent
        self.setAttribute(Qt.WidgetAttribute.WA_MacShowFocusRect, False)

        # （，+）
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 0, 10, 0)
        main_layout.setSpacing(0)

        # See code.
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 4, 0, 4)
        content_layout.setSpacing(2)

        # -  CaptionLabel
        self._placeholder_label = CaptionLabel(text=self._placeholder_text)
        self._placeholder_label.setObjectName("placeholderLabel")
        content_layout.addWidget(self._placeholder_label)

        # （ FlowLayout ）
        self._flow_widget = QWidget()
        self._flow_widget.setObjectName("flowWidget")
        self._flow_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self._flow_layout = FlowLayout(self._flow_widget)
        self._flow_layout.setContentsMargins(0, 0, 0, 0)
        self._flow_layout.setVerticalSpacing(4)
        self._flow_layout.setHorizontalSpacing(4)
        content_layout.addWidget(self._flow_widget, 1)
        self._flow_widget.hide()

        # -  BodyLabel
        # V ， Fluent Design
        self._arrow_label = BodyLabel(text="▾")
        self._arrow_label.setObjectName("arrowLabel")

        # See code.
        main_layout.addWidget(content_widget, 1)  # See code.
        main_layout.addWidget(self._arrow_label)  # See code.

    def _apply_theme(self) -> None:
        """Apply theme style"""
        # qss ，
        OdQtStyleSheet.MULTI_SELECTION_COMBO_BOX.apply(self)

    def _update_grid_layout(self):
        """
        Update the tag layout using FlowLayout and dynamically adjust the parent widget width

        Core logic:
        1. Calculate and set the appropriate width through the parent widget's public interface
        2. Clear all existing elements in the FlowLayout
        3. Add all tags to the FlowLayout

        This avoids the issue of tags wrapping prematurely while adhering to the encapsulation principle.
        """
        if not self._tags:
            return

        parent = self.parent()
        # ，
        if parent and hasattr(parent, "calculate_and_set_width_for_tags"):
            parent.calculate_and_set_width_for_tags(self._tags)

        # 2： FlowLayout
        while self._flow_layout.count():
            item: FluentTagLabel = self._flow_layout.takeAt(0)  # type: ignore
            if item is not None:
                item.setParent(None)

        # 3： FlowLayout
        # ，FlowLayout ，
        for tag in self._tags:
            # ，
            tag.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            self._flow_layout.addWidget(tag)

    def mousePressEvent(self, event):
        """Mouse press event"""
        self.clicked.emit()
        super().mousePressEvent(event)

    def update_tags(self, tags: list[QWidget]) -> None:
        """
        Args:
            tags: FluentTagLabel
        """
        # FluentTagLabel
        self._tags = [tag for tag in tags if isinstance(tag, FluentTagLabel)]

        if not self._tags:
            # ， FlowLayout
            self._placeholder_label.show()
            self._flow_widget.hide()
            self._arrow_label.show()
            self.setMinimumHeight(32)
        else:
            # ， FlowLayout
            self._placeholder_label.hide()
            self._flow_widget.show()
            self._arrow_label.show()

            # ，
            self._update_grid_layout()


class MultiSelectionComboBox(QWidget, AdapterInitMixin):
    """
    Multi-selection dropdown component, integrated with qfluentwidgets theme system

    Style files:
        - Dark theme: src/one_dragon_qt/_rc/qss/dark/multi_selection_combo_box.qss
        - Light theme: src/one_dragon_qt/_rc/qss/light/multi_selection_combo_box.qss

    Width settings and tag display strategy:

    1. fixed_width mode: fixed width, tags wrap automatically within the fixed width
       - Applicable scenarios: when precise control of component width is needed
       - Example: fixed_width=400, component always maintains 400px width, tags wrap automatically when many

    2. max_width + min_width mode: dynamic width, expands from minimum to maximum width
       - Applicable scenarios: when adaptive behavior is needed (e.g., SettingCard)
       - Initially displays min_width (e.g., 200px)
       - After adding tags, width automatically increases to accommodate more tags
       - When max_width is reached, tags start wrapping
       - Example: min_width=200, max_width=400, width gradually increases from 200px to 400px, then wraps

    3. Only min_width (no max_width): unlimited width expansion
       - Applicable scenarios: basic components, free expansion required
       - Starts from min_width, width grows indefinitely with number of tags
       - Example: min_width=200, max_width=None, width increases infinitely from 200px
    """

    selection_changed = Signal(list)  # ，

    def __init__(
        self,
        parent=None,
        max_width: int | None = None,
        fixed_width: int | None = None,
        min_width: int | None = None,
    ) -> None:
        """
        Initialize the multi-selection dropdown

        Args:
            parent: parent widget
            max_width: maximum width limit for FlowLayout, None means unlimited width (free expansion)
            fixed_width: fixed width, if set, max_width is ignored; default is None
            min_width: minimum width, default is None (uses the default value of fixed_width, 200)
        """
        QWidget.__init__(self, parent)
        AdapterInitMixin.__init__(self)

        self._items: list[ConfigItem] = []  # ConfigItem
        self._selected_items: list[ConfigItem] = []  # ConfigItem
        self._placeholder_text: str = "请选择..."
        self._max_width = max_width
        self._fixed_width = fixed_width
        self._min_width = (
            min_width
            if min_width is not None
            else (200 if fixed_width is None else None)
        )
        self._menu = None  # See code.

        self._setup_ui()

        # （StyleSheetBase ）
        self._apply_theme()

    def _setup_ui(self) -> None:
        """UI"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._dropdown_btn = FluentDropdownButton(
            self._placeholder_text, self._max_width
        )
        self._dropdown_btn.clicked.connect(self._toggle_dropdown_menu)

        layout.addWidget(self._dropdown_btn)

        # See code.
        if self._fixed_width is not None:
            # ，
            self.setFixedWidth(self._fixed_width)
        else:
            # See code.
            if self._min_width is not None:
                self.setMinimumWidth(self._min_width)
            else:
                self.setMinimumWidth(200)

            self.setSizePolicy(
                QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred
            )

    def _apply_theme(self) -> None:
        """Apply theme style"""
        # qss
        OdQtStyleSheet.MULTI_SELECTION_COMBO_BOX.apply(self)

    def add_item(self, item: ConfigItem) -> None:
        """
        Args:
            item: ConfigItem
        """
        if item not in self._items:
            self._items.append(item)

    def add_items(self, items: list[ConfigItem]) -> None:
        """
        Args:
            items: ConfigItem
        """
        for item in items:
            if item not in self._items:
                self._items.append(item)

    def set_items(self, items: list[ConfigItem]) -> None:
        """
        Set the item list (will clear existing items)

        Args:
            items: list of ConfigItem objects
        """
        self.clear_items()
        self.add_items(items)

    def clear_items(self) -> None:
        """Clear all items"""
        self._items.clear()
        self.clear_selection()

    def clear_selection(self) -> None:
        """Clear selection"""
        self._selected_items.clear()
        self._update_tags()

    def get_selected_items(self) -> list[ConfigItem]:
        """ConfigItem"""
        return self._selected_items.copy()

    def set_value(self, value: list, emit_signal: bool = True) -> None:
        """
        Set selected values

        Args:
            value: List of selected values (can be display text list or actual value list, matched via ConfigItem.value)
            emit_signal: Whether to emit signal
        """
        if not emit_signal:
            self.blockSignals(True)

        if value is None or len(value) == 0:
            self._selected_items = []
        else:
            # ConfigItem.value
            self._selected_items = []
            for item in self._items:
                if item.value in value:
                    self._selected_items.append(item)

        self._update_tags()

        if not emit_signal:
            self.blockSignals(False)

    def get_value(self) -> list:
        """
        Get selected value list (actual values, not display text)

        Returns:
            List of selected actual values
        """
        return [item.value for item in self._selected_items]

    def init_with_value(self, target_value: list[Any] | None = None) -> None:
        """
        Initialize with target value, without emitting events

        Args:
            target_value: List of target values
        """
        self.set_value(target_value, emit_signal=False)

    def set_placeholder_text(self, text: str) -> None:
        """Set placeholder text"""
        self._placeholder_text = text
        self._dropdown_btn._placeholder_label.setText(text)
        if not self._selected_items:
            self._dropdown_btn._placeholder_label.show()

    def setMinimumWidth(self, min_width: int) -> None:
        """Set minimum width"""
        super().setMinimumWidth(min_width)
        self._dropdown_btn.setMinimumWidth(min_width)

    def setMaximumWidth(self, max_width: int) -> None:
        """Set maximum width"""
        super().setMaximumWidth(max_width)
        self._dropdown_btn.setMaximumWidth(max_width)

    def setDynamicWidth(self, width: int) -> None:
        """Dynamically set width (set both minimum and maximum width)"""
        self.setMinimumWidth(width)
        self.setMaximumWidth(width)

    def setFixedWidth(self, width: int) -> None:
        """Set fixed width"""
        super().setFixedWidth(width)
        self._dropdown_btn.setFixedWidth(width)
        self._dropdown_btn._update_grid_layout()

    def calculate_and_set_width_for_tags(self, tags: list) -> None:
        """
        Calculate and set appropriate width based on tag list

        This method encapsulates the width calculation logic to prevent child components from directly accessing the parent component's private properties.
        Width is adjusted only in dynamic width mode (non-fixed_width mode).

        Args:
            tags: List of FluentTagLabel objects
        """
        # ，
        if self._fixed_width is not None:
            return

        if not tags:
            return

        # See code.
        tag_spacing = 4  # FlowLayout
        total_width = 0

        for tag in tags:
            # get_text_width()
            # QFontMetrics ， sizeHint()，
            tag_width = tag.get_text_width()
            total_width += tag_width + tag_spacing

        # （）
        if tags:
            total_width -= tag_spacing

        # （10px + 10px）
        total_width += 20

        # （ min_width  max_width ）
        min_w = self._min_width if self._min_width is not None else 200
        max_w = self._max_width if self._max_width is not None else float("inf")

        # ： [min_w, max_w]
        needed_width = max(min_w, min(total_width, max_w))

        # See code.
        self.setMinimumWidth(int(needed_width))

    def _toggle_dropdown_menu(self) -> None:
        """/"""
        # ，
        if self._menu is not None and self._menu.isVisible():
            self._menu.close()
            self._menu = None
        else:
            self._show_dropdown_menu()

    def _show_dropdown_menu(self) -> None:
        """Show dropdown menu"""
        # CheckableMenu，，
        self._menu = CheckableMenu(parent=self)

        # Action
        for item in self._items:
            action = Action(text=item.ui_text, checkable=True)
            action.setChecked(item in self._selected_items)
            # lambda  item，
            action.triggered.connect(
                lambda checked, i=item: self._on_item_triggered(i, checked)
            )
            self._menu.addAction(action)

        # ， DROP_DOWN
        button_rect = self._dropdown_btn.geometry()
        self._menu.exec(
            self._dropdown_btn.mapToGlobal(button_rect.bottomLeft()),
            aniType=MenuAnimationType.DROP_DOWN,
        )

    def _on_item_triggered(self, item: ConfigItem, checked: bool) -> None:
        """
        Args:
            item:  ConfigItem 
            checked:
        """
        if checked:
            if item not in self._selected_items:
                self._selected_items.append(item)
        else:
            if item in self._selected_items:
                self._selected_items.remove(item)

        # See code.
        self._update_tags()
        # See code.
        self.selection_changed.emit(self.get_value())

        # adapter （）
        if self.adapter is not None:
            self.adapter.set_value(self.get_value())

    def _on_tag_close_clicked(self, value: object) -> None:
        """
        Args:
            value:  value
        """
        # value  ConfigItem
        for item in self._selected_items:
            if item.value == value:
                self._selected_items.remove(item)
                # See code.
                self._update_tags()
                # See code.
                self.selection_changed.emit(self.get_value())

                # adapter （）
                if self.adapter is not None:
                    self.adapter.set_value(self.get_value())
                break

    def _update_tags(self) -> None:
        """
        Update tag display

        Create FluentTagLabel based on _selected_items and update it into dropdown_btn.
        This method is called when the selection state changes.
        """
        tags = []
        for item in self._selected_items:
            # See code.
            tag = FluentTagLabel(item.ui_text, item.value)
            # See code.
            tag.close_clicked.connect(self._on_tag_close_clicked)
            tags.append(tag)

        # （ _update_grid_layout）
        self._dropdown_btn.update_tags(tags)

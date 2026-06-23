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
    """Fluent 风格标签控件，显示选中的项，带关闭按钮"""

    close_clicked = Signal(object)  # ， value

    def __init__(self, text: str, value: object, parent: QWidget | None = None) -> None:
        """初始化标签

        Args:
            text: 标签显示的文本
            value: 标签对应的值
            parent: 父组件
        """
        super().__init__(parent)
        self._text = text
        self._value = value
        self._text_label = None  # ，
        self._setup_ui()
        self._apply_theme()

    def _setup_ui(self) -> None:
        """设置UI"""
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
        """应用主题样式"""
        # qss ，
        OdQtStyleSheet.MULTI_SELECTION_COMBO_BOX.apply(self)

    def get_text_width(self) -> int:
        """获取标签文本的实际宽度（使用 QFontMetrics 精确计算）

        注意：
        1. 不使用 sizeHint() 的原因是，标签刚创建时样式表可能未完全应用，
           sizeHint() 会基于默认字体计算，导致宽度不准确。
        2. 使用实际的 BodyLabel 控件的字体进行计算，确保与渲染使用相同的字体，
           避免硬编码字体导致的宽度偏差。

        Returns:
            标签的总宽度（像素），包括边距、文本、间距和关闭按钮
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
    """Fluent 风格下拉按钮，内部显示标签（自动换行）"""

    clicked = Signal()  # See code.

    def __init__(
        self, placeholder_text: str = "请选择...", max_width: int = None, parent=None
    ) -> None:
        """初始化下拉按钮

        Args:
            placeholder_text: 占位符文本
            max_width: 最大宽度限制，None 表示不限制
            parent: 父组件
        """
        super().__init__(parent)
        self._placeholder_text = placeholder_text
        self._max_width = max_width
        self._tags: list[FluentTagLabel] = []
        self._setup_ui()
        self._apply_theme()

    def _setup_ui(self) -> None:
        """设置UI"""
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
        """应用主题样式"""
        # qss ，
        OdQtStyleSheet.MULTI_SELECTION_COMBO_BOX.apply(self)

    def _update_grid_layout(self):
        """使用 FlowLayout 更新标签布局，并动态调整父组件宽度

        核心逻辑：
        1. 通过父组件的公共接口计算并设置合适的宽度
        2. 清除 FlowLayout 中的所有现有元素
        3. 将所有标签添加到 FlowLayout

        这样可以避免标签提前换行的问题，同时遵循封装原则。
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
        """鼠标点击事件"""
        self.clicked.emit()
        super().mousePressEvent(event)

    def update_tags(self, tags: list[QWidget]) -> None:
        """更新显示的标签

        Args:
            tags: FluentTagLabel 对象列表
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
    """支持多选的下拉框组件，集成 qfluentwidgets 主题系统

    样式文件：
        - 暗色主题：src/one_dragon_qt/_rc/qss/dark/multi_selection_combo_box.qss
        - 亮色主题：src/one_dragon_qt/_rc/qss/light/multi_selection_combo_box.qss

    宽度设置与标签显示策略：

    宽度设置与标签显示策略：
    1. fixed_width 模式：固定宽度，标签在固定宽度内自动换行
       - 适用场景：需要精确控制组件宽度的场合
       - 示例：fixed_width=400，组件始终保持 400px 宽度，标签多时自动换行

    2. max_width + min_width 模式：动态宽度，从最小宽度扩展到最大宽度
       - 适用场景：SettingCard 等需要自适应的场景
       - 初始显示 min_width（如 200px）
       - 添加标签后，宽度自动增加以容纳更多标签
       - 达到 max_width 后，开始换行
       - 示例：min_width=200, max_width=400，宽度从 200px 逐步增加到 400px，超过后换行

    3. 只有 min_width（无 max_width）：宽度无限制扩展
       - 适用场景：基础组件，需要自由扩展
       - 从 min_width 开始，宽度随标签数量无限增长
       - 示例：min_width=200, max_width=None，宽度从 200px 开始无限增加
    """

    selection_changed = Signal(list)  # ，

    def __init__(
        self,
        parent=None,
        max_width: int | None = None,
        fixed_width: int | None = None,
        min_width: int | None = None,
    ) -> None:
        """初始化多选下拉框

        Args:
            parent: 父组件
            max_width: FlowLayout 的最大宽度限制，None 表示不限制宽度，可自由扩展
            fixed_width: 固定宽度，如果设置则忽略 max_width，默认为 None
            min_width: 最小宽度，默认为 None（使用 fixed_width 的默认值 200）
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
        """设置UI"""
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
        """应用主题样式"""
        # qss
        OdQtStyleSheet.MULTI_SELECTION_COMBO_BOX.apply(self)

    def add_item(self, item: ConfigItem) -> None:
        """添加一个选项

        Args:
            item: ConfigItem 对象
        """
        if item not in self._items:
            self._items.append(item)

    def add_items(self, items: list[ConfigItem]) -> None:
        """批量添加选项

        Args:
            items: ConfigItem 对象列表
        """
        for item in items:
            if item not in self._items:
                self._items.append(item)

    def set_items(self, items: list[ConfigItem]) -> None:
        """设置选项列表（会清空现有选项）

        Args:
            items: ConfigItem 对象列表
        """
        self.clear_items()
        self.add_items(items)

    def clear_items(self) -> None:
        """清空所有选项"""
        self._items.clear()
        self.clear_selection()

    def clear_selection(self) -> None:
        """清空选中"""
        self._selected_items.clear()
        self._update_tags()

    def get_selected_items(self) -> list[ConfigItem]:
        """获取当前选中的 ConfigItem 对象列表"""
        return self._selected_items.copy()

    def set_value(self, value: list, emit_signal: bool = True) -> None:
        """设置选中的值

        Args:
            value: 选中的值列表（可以是显示文本列表或实际值列表，通过 ConfigItem.value 匹配）
            emit_signal: 是否发射信号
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
        """获取选中的值列表（实际值，不是显示文本）

        Returns:
            选中的实际值列表
        """
        return [item.value for item in self._selected_items]

    def init_with_value(self, target_value: list[Any] | None = None) -> None:
        """根据目标值初始化，不抛出事件

        Args:
            target_value: 目标值列表
        """
        self.set_value(target_value, emit_signal=False)

    def set_placeholder_text(self, text: str) -> None:
        """设置占位符文本"""
        self._placeholder_text = text
        self._dropdown_btn._placeholder_label.setText(text)
        if not self._selected_items:
            self._dropdown_btn._placeholder_label.show()

    def setMinimumWidth(self, min_width: int) -> None:
        """设置最小宽度"""
        super().setMinimumWidth(min_width)
        self._dropdown_btn.setMinimumWidth(min_width)

    def setMaximumWidth(self, max_width: int) -> None:
        """设置最大宽度"""
        super().setMaximumWidth(max_width)
        self._dropdown_btn.setMaximumWidth(max_width)

    def setDynamicWidth(self, width: int) -> None:
        """动态设置宽度（同时设置最小和最大宽度）"""
        self.setMinimumWidth(width)
        self.setMaximumWidth(width)

    def setFixedWidth(self, width: int) -> None:
        """设置固定宽度"""
        super().setFixedWidth(width)
        self._dropdown_btn.setFixedWidth(width)
        self._dropdown_btn._update_grid_layout()

    def calculate_and_set_width_for_tags(self, tags: list) -> None:
        """根据标签列表计算并设置合适的宽度

        该方法封装了宽度计算逻辑，避免子组件直接访问父组件的私有属性。
        仅在动态宽度模式下（非 fixed_width 模式）调整宽度。

        Args:
            tags: FluentTagLabel 对象列表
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
        """切换下拉菜单显示/隐藏"""
        # ，
        if self._menu is not None and self._menu.isVisible():
            self._menu.close()
            self._menu = None
        else:
            self._show_dropdown_menu()

    def _show_dropdown_menu(self) -> None:
        """显示下拉菜单"""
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
        """当菜单项被点击时处理选中状态

        Args:
            item: 被点击的 ConfigItem 对象
            checked: 是否选中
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
        """当标签关闭按钮被点击时移除对应项

        Args:
            value: 被关闭标签的 value 值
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
        """更新标签显示

        根据 _selected_items 创建 FluentTagLabel，并更新到 dropdown_btn 中。
        这个方法会在选中状态改变时被调用。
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

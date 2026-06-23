from enum import Enum
from typing import Iterable, List, Optional, Union

from PySide6.QtCore import QEvent, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QShowEvent
from qfluentwidgets import FluentIconBase, ToolTip

from one_dragon.base.config.config_item import ConfigItem
from one_dragon_qt.services.styles_manager import OdQtStyleSheet
from one_dragon_qt.utils.layout_utils import IconSize, Margins
from one_dragon_qt.widgets.adapter_init_mixin import AdapterInitMixin
from one_dragon_qt.widgets.multi_selection_combo_box import MultiSelectionComboBox
from one_dragon_qt.widgets.setting_card.setting_card_base import SettingCardBase


class MultiSelectionComboBoxSettingCard(SettingCardBase, AdapterInitMixin):
    """
    Custom setting card class with multi-selection combo box.

    Height and width characteristics:
    1. Height auto-adaptation:
       - Default state (no selection): fixed height 50px, consistent with other SettingCards
       - When items selected: auto-adjust based on combo_box height using setMinimumHeight
       - Remove parent's setFixedHeight(50) restriction, change to setMaximumHeight(16777215)

    2. Combo Box width calculation:
       - Auto-calculate available width of setting card
       - Available width = card total width - left content (icon + title + spacing) - right margin
       - Set min_width=200 (minimum width)
       - Set max_width=available width (maximum width, not exceeding setting card width)

    3. Label display strategy:
       - Initially display 200px width
       - After adding labels, width gradually increases from 200px to max_width
       - Upon reaching max_width, labels auto-wrap without expanding setting card width
    """

    value_changed = Signal(list)

    def __init__(self,
                 icon: Union[str, QIcon, FluentIconBase],
                 title: str,
                 content: Optional[str] = None,
                 icon_size: IconSize = IconSize(16, 16),
                 margins: Margins = Margins(16, 16, 0, 16),
                 options_enum: Optional[Iterable[Enum]] = None,
                 options_list: Optional[List[ConfigItem]] = None,
                 tooltip: Optional[str] = None,
                 parent=None
                 ):

        SettingCardBase.__init__(
            self,
            icon=icon,
            title=title,
            content=content,
            icon_size=icon_size,
            margins=margins,
            parent=parent
        )
        AdapterInitMixin.__init__(self)

        # margins
        self._margins = margins

        # ，，
        self.setMaximumHeight(16777215)  # QWIDGETSIZE_MAX

        # max_width
        self._max_width_calculated = False

        # （）
        self.combo_box = MultiSelectionComboBox(self, min_width=200)
        # ，(32px)card50px
        # 9px + combo_box32px + 9px = 50px
        self.combo_box.setContentsMargins(0, 9, 0, 9)
        self.hBoxLayout.addWidget(self.combo_box, 0, Qt.AlignmentFlag.AlignRight)
        self.hBoxLayout.addSpacing(16)

        # See code.
        self.tooltip_text: str = tooltip
        self._tooltip: Optional[ToolTip] = None
        if self.with_tooltip:
            self.titleLabel.installEventFilter(self)

        # See code.
        self._opts_list: List[ConfigItem] = []
        self._initialize_options(options_enum, options_list)

        # See code.
        self.combo_box.selection_changed.connect(self._on_selection_changed)

        # combo_box ，
        self.combo_box.installEventFilter(self)

        # （ combo_box ）
        OdQtStyleSheet.MULTI_SELECTION_COMBO_BOX.apply(self.combo_box)

    def showEvent(self, event: QShowEvent) -> None:
        """combo_box"""
        super().showEvent(event)

        # See code.
        if not self._max_width_calculated:
            self._max_width_calculated = True
            # ，
            QTimer.singleShot(0, self._update_combo_box_max_width)

    def _initialize_options(self, options_enum: Optional[Iterable[Enum]], options_list: Optional[List[ConfigItem]]) -> None:
        """Initialize multi-selection combo box options from an enum or list."""
        if options_enum:
            opts = []
            for opt in options_enum:
                if isinstance(opt.value, ConfigItem):
                    self._opts_list.append(opt.value)
                    opts.append(opt.value)
            self.combo_box.add_items(opts)
        elif options_list:
            self._opts_list = options_list.copy()
            self.combo_box.add_items(options_list)

    def eventFilter(self, obj, event: QEvent) -> bool:
        """Handle mouse events for the title label and resize events for the combo box."""
        # See code.
        if obj == self.titleLabel:
            if event.type() == QEvent.Type.Enter:
                self._show_tooltip()
            elif event.type() == QEvent.Type.Leave:
                self._hide_tooltip()

        # combo_box ，
        if obj == self.combo_box and event.type() == QEvent.Type.Resize:
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0, self._update_card_height)

        return super().eventFilter(obj, event)

    def _update_card_height(self) -> None:
        """combo_box"""
        # combo_box （ contentsMargins）
        combo_margins = self.combo_box.contentsMargins()
        dropdown_btn = self.combo_box._dropdown_btn
        dropdown_height = dropdown_btn.minimumHeight()
        combo_box_height = dropdown_height + combo_margins.top() + combo_margins.bottom()

        # See code.
        card_margins = self.contentsMargins()
        new_min_height = combo_box_height + card_margins.top() + card_margins.bottom()
        self.setMinimumHeight(new_min_height)

        # See code.
        self.updateGeometry()

    def _update_combo_box_max_width(self) -> None:
        """Defer calculation and setting of combo_box max width (after layout is complete)."""
        # setting card
        card_width = self.width()

        # See code.
        left_content_width = 0

        # See code.
        if hasattr(self, 'iconLabel'):
            left_content_width += self.iconLabel.width()

        # See code.
        left_content_width += self._margins.top  # margins.top

        # vBoxLayout （）
        # sizeHint() ， width() 0
        title_width = self.titleLabel.sizeHint().width()
        content_width = self.contentLabel.sizeHint().width() if self.contentLabel.isVisible() else 0
        vbox_width = max(title_width, content_width)
        left_content_width += vbox_width

        # vBoxLayout
        left_content_width += self._margins.bottom  # margins.bottom  vBox

        # 16px
        right_spacing = 16

        # card
        card_margins = self.contentsMargins()

        # = card -  -  -
        available_width = card_width - left_content_width - right_spacing - card_margins.left() - card_margins.right()

        # available_width  200px
        available_width = max(200, available_width)

        # combo_box  _max_width
        self.combo_box._max_width = available_width

        # setMaximumWidth ，
        self.combo_box.setMaximumWidth(available_width)

        # ，
        if self.combo_box._selected_items:
            self.combo_box._dropdown_btn._update_grid_layout()

    @property
    def with_tooltip(self) -> bool:
        """tooltip"""
        return self.tooltip_text is not None and len(self.tooltip_text) > 0

    def _show_tooltip(self) -> None:
        """Show tooltip."""
        if self.with_tooltip:
            if self._tooltip:
                self._tooltip.close()
            self._tooltip = ToolTip(self.tooltip_text, self)
            self._tooltip.shadowEffect.setColor(QColor(0, 0, 0, 15))
            self._tooltip.shadowEffect.setOffset(0, 1)
            self._tooltip.setDuration(0)

            # See code.
            label_pos = self.titleLabel.mapToGlobal(self.titleLabel.rect().topLeft())
            x = label_pos.x() - 64
            y = label_pos.y() - self._tooltip.size().height() - 10
            self._tooltip.move(x, y)
            self._tooltip.show()

    def _hide_tooltip(self) -> None:
        """Hide tooltip."""
        if self._tooltip:
            self._tooltip.close()
            self._tooltip = None

    def set_options_by_list(self, options: List[ConfigItem]) -> None:
        """Set multi-selection combo box options via a ConfigItem list."""
        self._opts_list = options.copy()
        self.combo_box.set_items(options)

    def _on_selection_changed(self, values: list) -> None:
        """Emit signal when selection changes."""
        self._update_desc()

        if self.adapter is not None:
            self.adapter.set_value(values)

        self.value_changed.emit(values)

        # ， combo_box
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self._update_card_height)

    def _update_desc(self) -> None:
        """Update description display."""
        selected_items = self.combo_box.get_selected_items()
        if selected_items:
            # See code.
            desc = selected_items[0].ui_desc
            if len(selected_items) > 1:
                desc = f"已选 {len(selected_items)} 项"
            self.setContent(desc)
        else:
            self.setContent("未选择")

    def set_value(self, value: list, emit_signal: bool = True) -> None:
        """Set the value of the multi-selection combo box."""
        self.combo_box.set_value(value, emit_signal=emit_signal)
        if not emit_signal:
            self._update_desc()

    def get_value(self) -> list:
        """Get the list of currently selected values."""
        return self.combo_box.get_value()

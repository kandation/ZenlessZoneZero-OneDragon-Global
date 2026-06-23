import json
from typing import Union, Optional

from PySide6.QtCore import Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout
from qfluentwidgets import FluentIcon, FluentIconBase, LineEdit, PushButton, ToolButton

from one_dragon.utils.i18_utils import gt
from one_dragon_qt.utils.layout_utils import Margins, IconSize
from one_dragon_qt.widgets.adapter_init_mixin import AdapterInitMixin
from one_dragon_qt.widgets.setting_card.setting_card_base import SettingCardBase
from one_dragon_qt.widgets.setting_card.yaml_config_adapter import YamlConfigAdapter
from one_dragon.i18n import Lng


class KeyValueSettingCard(SettingCardBase, AdapterInitMixin):
    """Key-value pair setting card with dynamic add/remove"""

    value_changed = Signal(str)

    def __init__(self,
                 icon: Union[str, QIcon, FluentIconBase], title: str, content: Optional[str] = None,
                 icon_size: IconSize = IconSize(16, 16),
                 margins: Margins = Margins(16, 16, 0, 16),
                 parent: Optional[QWidget] = None):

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
        self.vBoxLayout.setSpacing(8)

        # ，
        self.main_layout = QVBoxLayout()
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(8)
        self.hBoxLayout.addLayout(self.main_layout)

        self.kv_layout = QVBoxLayout()  # See code.
        self.main_layout.addLayout(self.kv_layout)

        self.add_btn = PushButton(FluentIcon.ADD, gt(Lng.UI_ADD_NEW), self)
        self.add_btn.clicked.connect(lambda: self._add_row())

        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.addWidget(self.add_btn)
        btn_layout.addSpacing(16)

        self.main_layout.addLayout(btn_layout)

        # ，
        self._add_row(emit_signal=False)

    def _add_row(self, key="", value="", emit_signal=True):
        """Add a row of key-value input"""
        row_widget = QWidget(self)
        row_layout = QHBoxLayout(row_widget)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(8)

        key_edit = LineEdit(self)
        key_edit.setPlaceholderText(gt(Lng.UI_K_F72C6FFA92))
        key_edit.setText(key)

        key_edit.editingFinished.connect(self._on_value_changed)

        value_edit = LineEdit(self)
        value_edit.setPlaceholderText(gt(Lng.UI_K_FE7509E0ED))
        value_edit.setText(value)

        value_edit.editingFinished.connect(self._on_value_changed)

        remove_btn = ToolButton(FluentIcon.DELETE, self)
        remove_btn.setFixedSize(30, 30)
        remove_btn.clicked.connect(lambda: self._remove_row(row_widget))
        remove_btn.setEnabled(self.kv_layout.count() > 0)

        row_layout.addWidget(key_edit)
        row_layout.addWidget(value_edit)
        row_layout.addWidget(remove_btn)
        row_layout.addSpacing(16)

        self.kv_layout.addWidget(row_widget)
        self._update_height()
        self._update_all_remove_buttons()

    def _remove_row(self, row_widget: QWidget):
        """Remove the specified row"""
        if self.kv_layout.count() <= 1:
            return

        self.kv_layout.removeWidget(row_widget)
        row_widget.deleteLater()
        self._on_value_changed()
        self._update_height()
        self._update_all_remove_buttons()

    def _clear_rows(self):
        """Clear all rows"""
        while self.kv_layout.count():
            child = self.kv_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def _update_height(self):
        """Update card height based on content"""
        # See code.
        min_height = 100  # See code.
        content_height = self.kv_layout.count() * 40 + 80  # 40px，
        new_height = max(min_height, content_height)
        self.setFixedHeight(new_height)

    def _update_all_remove_buttons(self):
        """Update all delete button states"""
        should_enable = self.kv_layout.count() > 1
        for i in range(self.kv_layout.count()):
            row_widget = self.kv_layout.itemAt(i).widget()
            if row_widget:
                remove_btn = row_widget.findChild(ToolButton)
                if remove_btn:
                    remove_btn.setEnabled(should_enable)

    def _block_signals(self, value: bool):
        """Disconnect all input box signal connections"""
        for i in range(self.kv_layout.count()):
            row_widget = self.kv_layout.itemAt(i).widget()
            if row_widget:
                line_edits = list(row_widget.findChildren(LineEdit))
                for line_edit in line_edits:
                    line_edit.blockSignals(value)

    def _on_value_changed(self):
        val = self.getValue()

        if self.adapter is not None:
            self.adapter.set_value(val)

        self.value_changed.emit(val)

    def getValue(self) -> str:
        """Get all key-value pairs, return a string in JSON format."""
        kv_dict = {}
        for i in range(self.kv_layout.count()):
            row_widget = self.kv_layout.itemAt(i).widget()
            if row_widget:
                line_edits = list(row_widget.findChildren(LineEdit))
                if len(line_edits) >= 2:
                    key_edit = line_edits[0]
                    value_edit = line_edits[1]
                    if key_edit.text().strip():
                        kv_dict[key_edit.text().strip()] = value_edit.text().strip()
        return json.dumps(kv_dict, ensure_ascii=False)

    def setValue(self, value: str, emit_signal: bool = True):
        """Set key-value pairs from a JSON string."""
        if not emit_signal:
            self._block_signals(True)

        self._clear_rows()
        try:
            if value:
                data = json.loads(value)
                for key, val in data.items():
                    self._add_row(key, str(val), emit_signal=emit_signal)

                # ，
                if self.kv_layout.count() == 0:
                    self._add_row(emit_signal=emit_signal)
            else:
                # ，
                self._add_row(emit_signal=emit_signal)
        except (json.JSONDecodeError, TypeError):
            # ，
            self._add_row(emit_signal=emit_signal)

        # ，
        self._update_height()
        self._update_all_remove_buttons()

        if not emit_signal:
            # See code.
            self._block_signals(False)

    def default_adapter_value(self) -> str:
        return ""

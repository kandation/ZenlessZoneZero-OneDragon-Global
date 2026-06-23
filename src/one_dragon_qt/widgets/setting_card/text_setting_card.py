from PySide6.QtCore import Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QHBoxLayout, QLineEdit
from qfluentwidgets import FluentIconBase, FluentIcon
from qfluentwidgets import LineEdit, ToolButton
from typing import Union, Optional

from one_dragon.utils.i18_utils import gt
from one_dragon_qt.utils.layout_utils import Margins, IconSize
from one_dragon_qt.widgets.adapter_init_mixin import AdapterInitMixin
from one_dragon_qt.widgets.setting_card.setting_card_base import SettingCardBase
from one_dragon_qt.widgets.setting_card.yaml_config_adapter import YamlConfigAdapter


class TextSettingCard(SettingCardBase, AdapterInitMixin):
    """Setting card class with text input box"""

    title: str

    value_changed = Signal(str)

    def __init__(self,
                 icon: Union[str, QIcon, FluentIconBase], title: str, content: Optional[str] = None,
                 icon_size: IconSize = IconSize(16, 16),
                 margins: Margins = Margins(16, 16, 0, 16),
                 input_placeholder: Optional[str] = None,
                 input_max_width: int = 300,
                 is_password: bool = False,  # See code.
                 parent=None):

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

        # See code.
        self.line_edit = LineEdit(self)
        self.line_edit.setMaximumWidth(input_max_width)
        self.line_edit.setPlaceholderText(gt(input_placeholder))
        self.line_edit.setClearButtonEnabled(True)

        # See code.
        if is_password:
            self.line_edit.setEchoMode(QLineEdit.EchoMode.Password)
            self.line_edit.setMaximumWidth(input_max_width - 45)

            # /
            self.toggle_button = ToolButton(FluentIcon.HIDE)
            self.toggle_button.setCheckable(True)
            self.toggle_button.setFixedSize(40, 33)  # See code.
            self.toggle_button.clicked.connect(self._toggle_password_visibility)

            # ，
            self.input_layout = QHBoxLayout()
            self.input_layout.setContentsMargins(0, 0, 0, 0)  # See code.
            self.input_layout.addWidget(self.line_edit)  # See code.
            self.input_layout.addSpacing(5)  # See code.
            self.input_layout.addWidget(self.toggle_button)  # See code.

            # See code.
            self.hBoxLayout.addLayout(self.input_layout, 1)
        else:
            # ，
            self.hBoxLayout.addWidget(self.line_edit, 1)

        # （）
        self.hBoxLayout.addSpacing(16)

        # See code.
        self.line_edit.editingFinished.connect(self._on_text_changed)

    def _toggle_password_visibility(self):
        """Toggle password display mode"""
        if self.toggle_button.isChecked():
            self.line_edit.setEchoMode(QLineEdit.EchoMode.Normal)  # See code.
            self.toggle_button.setIcon(FluentIcon.VIEW)
        else:
            self.line_edit.setEchoMode(QLineEdit.EchoMode.Password)  # See code.
            self.toggle_button.setIcon(FluentIcon.HIDE)

    def _on_text_changed(self) -> None:
        """Handle text change event"""
        val = self.line_edit.text()

        if self.adapter is not None:
            self.adapter.set_value(val)

        self.value_changed.emit(val)

    def setValue(self, value: str, emit_signal: bool = True) -> None:
        """Set the value of the input box"""
        if not emit_signal:
            self.line_edit.blockSignals(True)
        self.line_edit.setText(value)
        if not emit_signal:
            self.line_edit.blockSignals(False)

    def getValue(self) -> str:
        """Get the value of the input box"""
        return self.line_edit.text()

    def default_adapter_value(self) -> str:
        return ""

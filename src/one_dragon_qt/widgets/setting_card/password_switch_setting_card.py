import hashlib

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QWidget
from qfluentwidgets import (
    Dialog,
    FluentIcon,
    FluentIconBase,
    IndicatorPosition,
    LineEdit,
    SwitchButton,
    ToolButton,
)

from one_dragon.utils.i18_utils import gt
from one_dragon_qt.utils.layout_utils import IconSize, Margins
from one_dragon_qt.widgets.adapter_init_mixin import AdapterInitMixin
from one_dragon_qt.widgets.setting_card.setting_card_base import SettingCardBase


class PasswordSwitchSettingCard(SettingCardBase, AdapterInitMixin):
    """Setting card class with password toggle switch"""

    value_changed = Signal(bool)

    def __init__(self,
                 icon: str | QIcon | FluentIconBase, title: str, content: str | None = None,
                 icon_size: IconSize = IconSize(16, 16),
                 margins: Margins = Margins(16, 16, 0, 16),
                 on_text_cn: str = "开",
                 off_text_cn: str = "关",
                 extra_btn: QWidget | None = None,
                 parent=None,
                 password_hint: str = "请输入密码",
                 password_hash: str = "",
                 dialog_title: str = "提示",
                 dialog_content: str = "密码错误，请重新输入",
                 dialog_button_text: str = "确定",
                 reverse_mode: bool = False):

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
        self.password_hash = password_hash
        self.password_hint = gt(password_hint)
        self.dialog_title = gt(dialog_title)
        self.dialog_content = gt(dialog_content)
        self.dialog_button_text = gt(dialog_button_text)
        self.reverse_mode: bool = reverse_mode

        # See code.
        self.btn = SwitchButton(parent=self, indicatorPos=IndicatorPosition.RIGHT)
        self.btn._offText = gt(off_text_cn)
        self.btn._onText = gt(on_text_cn)
        self.btn.label.setText(self.btn._offText)
        self.btn.checkedChanged.connect(self._on_value_changed)

        # See code.
        self.password = LineEdit()
        self.password.setPlaceholderText(self.password_hint)
        self.password.setMinimumWidth(210)
        self.password.setClearButtonEnabled(True)
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setMaximumWidth(self.password.maximumWidth() - 45)

        # /
        self.toggle_button = ToolButton(FluentIcon.HIDE)
        self.toggle_button.setCheckable(True)
        self.toggle_button.setFixedSize(40, 33)  # See code.
        self.toggle_button.clicked.connect(self._toggle_password_visibility)

        # ，
        self.password_layout = QHBoxLayout()
        self.password_layout.setContentsMargins(0, 0, 0, 0)  # See code.
        self.password_layout.addWidget(self.password)  # See code.
        self.password_layout.addSpacing(5)  # See code.
        self.password_layout.addWidget(self.toggle_button)  # See code.

        # See code.
        self.extra_btn = extra_btn
        if self.extra_btn is not None:
            self.hBoxLayout.addWidget(self.extra_btn, 0, Qt.AlignmentFlag.AlignRight)
            self.hBoxLayout.addSpacing(16)
        self.hBoxLayout.addWidget(self.btn, 0, Qt.AlignmentFlag.AlignRight)
        self.hBoxLayout.addSpacing(16)
        self.hBoxLayout.insertLayout(4, self.password_layout, 0)

    def _set_extra_button_enabled(self, value: bool) -> None:
        if self.extra_btn is not None:
            self.extra_btn.setEnabled(value)

    def _toggle_password_visibility(self) -> None:
        """Toggle password display mode"""
        if self.toggle_button.isChecked():
            self.password.setEchoMode(QLineEdit.EchoMode.Normal)  # See code.
            self.toggle_button.setIcon(FluentIcon.VIEW)
        else:
            self.password.setEchoMode(QLineEdit.EchoMode.Password)  # See code.
            self.toggle_button.setIcon(FluentIcon.HIDE)

    def _is_password_required(self, value: bool) -> bool:
        """Determine whether the current toggle direction requires password verification"""
        return value != self.reverse_mode

    def _is_password_valid(self) -> bool:
        """Check if the currently entered password is correct"""
        password_hash = hashlib.sha256(self.password.text().encode()).hexdigest()
        return password_hash == self.password_hash

    def _show_password_error_dialog(self) -> None:
        """Display password error prompt"""
        dialog = Dialog(self.dialog_title, self.dialog_content, self)
        dialog.setTitleBarVisible(False)
        dialog.yesButton.setText(self.dialog_button_text)
        dialog.cancelButton.hide()
        dialog.exec()

    def _on_value_changed(self, value: bool) -> None:
        # See code.
        if self._is_password_required(value) and not self._is_password_valid():
            self._show_password_error_dialog()
            value = not value
            self.setValue(value, emit_signal=False)
            return

        self._set_extra_button_enabled(value)
        if self.adapter is not None:
            self.adapter.set_value(value)
        self.value_changed.emit(value)

    def setValue(self, value: bool, emit_signal: bool = True) -> None:
        """Set the switch state and update the text"""
        if not emit_signal:
            self.btn.blockSignals(True)
        self.btn.setChecked(value)
        if not emit_signal:
            self.btn.blockSignals(False)

    def default_adapter_value(self) -> bool:
        return False

    def _on_adapter_value_applied(self, value: bool) -> None:
        self._set_extra_button_enabled(bool(value))

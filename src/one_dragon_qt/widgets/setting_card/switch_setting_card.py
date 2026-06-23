from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from qfluentwidgets import FluentIconBase
from qfluentwidgets import SwitchButton, IndicatorPosition
from typing import Union, Optional

from one_dragon.utils.i18_utils import gt
from one_dragon_qt.utils.layout_utils import Margins, IconSize
from one_dragon_qt.widgets.adapter_init_mixin import AdapterInitMixin
from one_dragon_qt.widgets.setting_card.setting_card_base import SettingCardBase
from one_dragon_qt.widgets.setting_card.yaml_config_adapter import YamlConfigAdapter


class SwitchSettingCard(SettingCardBase, AdapterInitMixin):
    """Setting card class with toggle switch"""

    value_changed = Signal(bool)

    def __init__(self,
                 icon: Union[str, QIcon, FluentIconBase], title: str, content: Optional[str] = None,
                 icon_size: IconSize = IconSize(16, 16),
                 margins: Margins = Margins(16, 16, 0, 16),
                 on_text_cn: str = "开",
                 off_text_cn: str = "关",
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
        self.btn = SwitchButton(parent=self, indicatorPos=IndicatorPosition.RIGHT)
        self.btn._offText = gt(off_text_cn)
        self.btn._onText = gt(on_text_cn)
        self.btn.label.setText(self.btn._offText)
        self.btn.checkedChanged.connect(self._on_value_changed)

        # See code.
        self.hBoxLayout.addWidget(self.btn, 0, Qt.AlignmentFlag.AlignRight)
        self.hBoxLayout.addSpacing(16)

    def _on_value_changed(self, value: bool):
        # See code.
        if self.adapter is not None:
            self.adapter.set_value(value)
        self.value_changed.emit(value)

    def setValue(self, value: bool, emit_signal: bool = True):
        """Set the switch state and update the text"""
        if not emit_signal:
            self.btn.blockSignals(True)
        self.btn.setChecked(value)
        if not emit_signal:
            self.btn.blockSignals(False)

    def default_adapter_value(self) -> bool:
        return False

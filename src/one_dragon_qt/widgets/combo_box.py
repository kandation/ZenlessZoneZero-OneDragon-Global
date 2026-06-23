from typing import Any, List, Optional

from qfluentwidgets import ComboBox as qtComboBox

from one_dragon.base.config.config_item import ConfigItem
from one_dragon_qt.widgets.adapter_init_mixin import AdapterInitMixin
from one_dragon_qt.widgets.setting_card.yaml_config_adapter import YamlConfigAdapter


class ComboBox(qtComboBox, AdapterInitMixin):

    def __init__(self, parent=None):
        qtComboBox.__init__(self, parent)
        AdapterInitMixin.__init__(self)

        self.adapter: Optional[YamlConfigAdapter] = None

        self.currentIndexChanged.connect(self._on_index_changed)

    def set_items(self, items: List[ConfigItem], target_value: Any = None) -> None:
        """
        Update items and try to reuse original items
        """
        self.blockSignals(True)

        old_data = self.currentData() if target_value is None else target_value
        old_len, new_len = len(self.items), len(items)
        new_idx = -1

        # See code.
        for i in range(min(old_len, new_len)):
            self.setItemText(i, items[i].ui_text)
            self.setItemData(i, items[i].value)
            if items[i].value == old_data:
                new_idx = i

        # See code.
        for i in range(new_len, old_len):
            self.removeItem(new_len)

        # See code.
        for i in range(old_len, new_len):
            item = items[i]
            self.addItem(item.ui_text, userData=item.value)
            if item.value == old_data:
                new_idx = i

        self.setCurrentIndex(new_idx)
        self.blockSignals(False)

    def init_with_value(self, target_value: Any = None) -> None:
        """
        :param target_value:
        :return:
        """
        self.blockSignals(True)
        self.setCurrentIndex(self.findData(target_value))
        self.blockSignals(False)

    def _on_index_changed(self, index: int) -> None:
        """Emit signal when index changes"""
        val = self.itemData(index)

        if self.adapter is not None:
            self.adapter.set_value(val)

    def setValue(self, value: object, emit_signal: bool = True) -> None:
        """Set the value of the combo box."""
        if not emit_signal:
            self.blockSignals(True)

        if value is None:
            self.last_index = -1
            self.setCurrentIndex(-1)
        else:
            for idx in range(self.count()):
                if self.itemData(idx) == value:
                    self.setCurrentIndex(idx)
                    break

        if not emit_signal:
            self.blockSignals(False)

    def getValue(self) -> object:
        """Get the value of the combo box."""
        return self.itemData(self.currentIndex())

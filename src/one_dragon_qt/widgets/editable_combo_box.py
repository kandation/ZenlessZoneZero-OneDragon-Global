from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCompleter

from qfluentwidgets import EditableComboBox as qtEditableComboBox
from one_dragon.base.config.config_item import ConfigItem
from typing import List, Any


class EditableComboBox(qtEditableComboBox):

    def __init__(self, parent=None):
        qtEditableComboBox.__init__(self, parent)

    def _onReturnPressed(self):
        """
        Subclass override
        Do not add new option to list
        """
        if not self.text():
            return

        index = self.findText(self.text())
        if index >= 0 and index != self.currentIndex():
            self._currentIndex = index
            self.currentIndexChanged.emit(index)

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
        self.set_completer_options(items)
        self.blockSignals(False)

    def init_with_value(self, target_value: Any = None) -> None:
        """
        :param target_value:
        :return:
        """
        self.blockSignals(True)
        self.setCurrentIndex(self.findData(target_value))
        self.blockSignals(False)

    def set_completer_options(self, options_list: List[ConfigItem]) -> None:
        """Initialize auto-completer"""
        completion_strings = [item.ui_text for item in options_list]
        completer = QCompleter(completion_strings)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)  # See code.
        completer.setFilterMode(Qt.MatchFlag.MatchContains)  # See code.
        self.setCompleter(completer)

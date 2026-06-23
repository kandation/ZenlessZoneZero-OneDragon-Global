from PySide6.QtCore import Signal
from qfluentwidgets import RoundMenu, Action, FluentIcon, Dialog
from one_dragon.utils import app_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.base.config.custom_config import UILanguageEnum
from one_dragon.i18n import Lng


class LanguageMenu(RoundMenu):
    """Language switch menu"""

    language_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self._init_menu()

    def _init_menu(self):
        """Initialize menu"""
        # See code.
        for lang_enum in UILanguageEnum:
            action = Action(
                FluentIcon.LANGUAGE,
                lang_enum.value.label,
                self
            )
            action.triggered.connect(lambda checked, lang=lang_enum.value.value: self._on_language_selected(lang))
            self.addAction(action)

    def _on_language_selected(self, language: str):
        """Triggered when a language is selected"""
        self.language_changed.emit(language)
        self.hide()

        # See code.
        dialog = Dialog(gt(Lng.UI_NOTICE), gt(Lng.UI_LANGUAGE_CHANGED_SUCCESSFULLY_PLEASE_RESTART_THE))
        dialog.setTitleBarVisible(False)
        dialog.yesButton.setText(gt(Lng.UI_RESTART_NOW))
        dialog.cancelButton.setText(gt(Lng.UI_RESTART_LATER))

        if dialog.exec():
            app_utils.start_one_dragon(True)

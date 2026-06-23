from typing import Optional, Dict, Any
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent
from qfluentwidgets import FluentIcon, PushButton
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.widgets.setting_card.multi_push_setting_card import MultiPushSettingCard
from one_dragon.i18n import Lng


class HistoryMixin:
    """
    History mixin class providing undo/redo functionality.

Classes using this mixin need to:
1. Call _init_history() in __init__
2. Implement abstract methods: _has_valid_context(), _apply_undo(), _apply_redo()
3. Optionally implement: _handle_specific_keys()
4. Call _add_history_record() when recording history.
    """

    def _init_history(self) -> None:
        """Initialize history related properties. Should be called in subclass __init__."""
        self.history: list = []
        self.history_index: int = -1
        self.undo_btn: Optional[PushButton] = None
        self.redo_btn: Optional[PushButton] = None
        self.history_opt: Optional[MultiPushSettingCard] = None

    def _create_history_ui(self) -> MultiPushSettingCard:
        """
        UI
        :return: /
        """
        self.undo_btn = PushButton(gt(Lng.UI_K_2305051ED0))
        self.undo_btn.setIcon(FluentIcon.CANCEL)
        self.undo_btn.clicked.connect(self._on_undo_clicked)
        self.undo_btn.setEnabled(False)

        self.redo_btn = PushButton(gt(Lng.UI_K_C7DB6D4F1A))
        self.redo_btn.setIcon(FluentIcon.SYNC)
        self.redo_btn.clicked.connect(self._on_redo_clicked)
        self.redo_btn.setEnabled(False)

        self.history_opt = MultiPushSettingCard(
            icon=FluentIcon.HISTORY,
            title=gt(Lng.UI_K_BA9DC6D2D4),
            content=gt(Lng.UI_K_D9106CCE1C),
            btn_list=[self.undo_btn, self.redo_btn]
        )

        self._update_undo_button_text()
        self._update_redo_button_text()

        return self.history_opt

    def _update_undo_button_text(self) -> None:
        """Update undo button text showing number of undo steps available."""
        if self.undo_btn is None:
            return

        undo_count = self.history_index + 1
        if undo_count == 0:
            self.undo_btn.setText(gt(Lng.UI_K_2305051ED0))
            self.undo_btn.setEnabled(False)
        else:
            self.undo_btn.setText(f"{gt(Lng.UI_K_2305051ED0)} ({undo_count})")
            self.undo_btn.setEnabled(True)

    def _update_redo_button_text(self) -> None:
        """Update redo button text showing number of redo steps available."""
        if self.redo_btn is None:
            return

        redo_count = len(self.history) - self.history_index - 1
        if redo_count == 0:
            self.redo_btn.setText(gt(Lng.UI_K_C7DB6D4F1A))
            self.redo_btn.setEnabled(False)
        else:
            self.redo_btn.setText(f"{gt(Lng.UI_K_C7DB6D4F1A)} ({redo_count})")
            self.redo_btn.setEnabled(True)

    def _update_history_buttons(self) -> None:
        """Update history button state"""
        self._update_undo_button_text()
        self._update_redo_button_text()

    def _clear_history(self) -> None:
        """Clear undo and redo history"""
        self.history.clear()
        self.history_index = -1
        self._update_undo_button_text()
        self._update_redo_button_text()

    def _add_history_record(self, change_record: Dict[str, Any]) -> None:
        """
        :param change_record:
        """
        # ，
        if self.history_index + 1 < len(self.history):
            self.history = self.history[:self.history_index + 1]

        # See code.
        self.history.append(change_record)
        self.history_index = len(self.history) - 1

        self._update_undo_button_text()
        self._update_redo_button_text()

    def _on_undo_clicked(self) -> None:
        """Undo the last operation"""
        if self.history_index < 0 or not self._has_valid_context():
            return

        # See code.
        current_change = self.history[self.history_index]

        # See code.
        self._apply_undo(current_change)

        # See code.
        self.history_index -= 1

        # See code.
        self._update_undo_button_text()
        self._update_redo_button_text()

    def _on_redo_clicked(self) -> None:
        """Redo the last undone operation"""
        if self.history_index + 1 >= len(self.history) or not self._has_valid_context():
            return

        # See code.
        self.history_index += 1

        # See code.
        current_change = self.history[self.history_index]

        # See code.
        self._apply_redo(current_change)

        # See code.
        self._update_undo_button_text()
        self._update_redo_button_text()

    def history_key_press_event(self, event: QKeyEvent) -> bool:
        """
        Handle keyboard shortcuts for history.
:param event: Keyboard event
:return: True if event is handled, False otherwise
        """
        if not self._has_valid_context():
            return False

        # Ctrl+Shift+Z
        if (event.key() == Qt.Key.Key_Z and
            event.modifiers() & Qt.KeyboardModifier.ControlModifier and
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self._on_redo_clicked()
            event.accept()
            return True

        # Ctrl+Z
        if (event.key() == Qt.Key.Key_Z and
            event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            self._on_undo_clicked()
            event.accept()
            return True

        # See code.
        return self._handle_specific_keys(event)

    def _handle_specific_keys(self, event: QKeyEvent) -> bool:
        """
        Handle subclass specific keyboard shortcuts.
:param event: Keyboard event
:return: True if event is handled, False otherwise
        """
        return False

    def _has_valid_context(self) -> bool:
        """
        Check if there is a valid operation context.
:return: Whether undo/redo can be performed
        """
        raise NotImplementedError("子类必须实现 _has_valid_context 方法")

    def _apply_undo(self, change_record: Dict[str, Any]) -> None:
        """
        :param change_record:
        """
        raise NotImplementedError("子类必须实现 _apply_undo 方法")

    def _apply_redo(self, change_record: Dict[str, Any]) -> None:
        """
        :param change_record:
        """
        raise NotImplementedError("子类必须实现 _apply_redo 方法")

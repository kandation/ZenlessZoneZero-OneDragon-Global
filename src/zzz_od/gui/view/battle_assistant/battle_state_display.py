from __future__ import annotations

import time
from typing import List, Dict, TYPE_CHECKING

from PySide6.QtCore import QTimer
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QTableWidgetItem, QWidget, QVBoxLayout
from qfluentwidgets import TableWidget, isDarkTheme, LineEdit

from one_dragon.base.conditional_operation.state_recorder import StateRecord, StateRecorder
from one_dragon.utils.i18_utils import gt
from one_dragon.i18n import Lng

if TYPE_CHECKING:
    from zzz_od.context.zzz_context import ZContext


# See code.
class StateIndicatorColors:
    """State indicator color definitions - supports light and dark themes"""
    @staticmethod
    def get_theme_colors(is_dark_theme: bool = False):
        if is_dark_theme:
            # -
            return {
                "deepest": QColor(76, 175, 80),     # See code.
                "deep": QColor(102, 187, 106),      # See code.
                "medium": QColor(129, 199, 132),    # See code.
                "light": QColor(165, 214, 167),     # See code.
                "lightest": QColor(200, 230, 201)   # See code.
            }
        else:
            # -
            return {
                "deepest": QColor(56, 142, 60),     # See code.
                "deep": QColor(76, 175, 80),        # See code.
                "medium": QColor(129, 199, 132),    # See code.
                "light": QColor(165, 214, 167),     # See code.
                "lightest": QColor(200, 230, 201)   # See code.
            }


class BattleStateDisplay(QWidget):

    def __init__(self, ctx: ZContext, parent=None):
        super().__init__(parent=parent)

        self.ctx: ZContext = ctx
        self.last_states: List[StateRecord] = []
        self.state_trigger_history: Dict[str, List[float]] = {}
        self._filter_text = ""  # ：

        # 1.
        self.filter_input = LineEdit(self)
        self.filter_input.setPlaceholderText(gt(Lng.UI_K_0FC32F1CDA))  # hint text
        self.table = TableWidget(self)  # See code.

        # 2.
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)  # 0
        layout.addWidget(self.filter_input)
        layout.addWidget(self.table)
        self.setLayout(layout)

        # 3.  self.table
        self.table.setBorderVisible(True)
        self.table.setBorderRadius(8)
        self.table.setWordWrap(True)
        self.table.setColumnCount(3)
        self.table.setColumnWidth(0, 150)
        self.table.setColumnWidth(1, 100)
        self.table.setColumnWidth(2, 60)
        self.table.verticalHeader().hide()
        self.table.setHorizontalHeaderLabels([
            gt(Lng.OP_K_3FEA7CA76C),
            gt(Lng.UI_K_990BF9D9B8),
            gt(Lng.UI_K_10D23D1F68),
        ])

        # 4.
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._update_display)

    def get_state_trigger_color(self, state_name: str, trigger_time: float) -> QColor:
        """Color selection based on the relative order of the last 5 triggers: newest = deepest; avoid duplicate accumulation in the same frame."""
        history = self.state_trigger_history.setdefault(state_name, [])
        # “”（）
        if not history or history[-1] != trigger_time:
            history.append(trigger_time)
            if len(history) > 5:
                history.pop(0)
        # （）
        theme_colors = StateIndicatorColors.get_theme_colors(isDarkTheme())
        # “”（0=，4=）；：
        try:
            rank_newest_first = history[::-1].index(trigger_time)
        except ValueError:
            rank_newest_first = 4
        if rank_newest_first == 0:
            return theme_colors["deepest"]
        elif rank_newest_first == 1:
            return theme_colors["deep"]
        elif rank_newest_first == 2:
            return theme_colors["medium"]
        elif rank_newest_first == 3:
            return theme_colors["light"]
        else:
            return theme_colors["lightest"]

    def set_update_display(self, to_update: bool) -> None:
        if to_update:
            self.update_timer.stop()
            self.update_timer.start(100)
        else:
            self.update_timer.stop()

    def _update_display(self) -> None:
        auto_op = self.ctx.auto_battle_context.auto_op
        if auto_op is None or not auto_op.is_running:
            self.table.setRowCount(0)
            return

        states = auto_op.usage_states
        state_recorders: list[StateRecorder] = []
        for state in states:
            recorder = self.ctx.auto_battle_context.state_record_service.get_state_recorder(state)
            if recorder is None:
                continue
            state_recorders.append(recorder)

        now = time.time()
        new_states = []
        for recorder in state_recorders:
            if recorder.last_record_time == -1:
                continue
            if (
                    recorder.last_record_time == 0
                    and
                    recorder.state_name.startswith(("前台-", "后台-"))
            ):
                continue
            new_states.append(StateRecord(recorder.state_name, recorder.last_record_time, recorder.last_value))

        # ：
        filter_text = self.filter_input.text().strip()
        if filter_text:
            keywords = filter_text.split()
            def sort_key(record: StateRecord):
                # See code.
                matches = any(keyword in record.state_name for keyword in keywords)
                # ( False  0),  ( True  1)
                # See code.
                return (not matches, record.state_name)
            new_states.sort(key=sort_key)
        else:
            # ，
            new_states.sort(key=lambda x: x.state_name)

        total = len(new_states)
        self.table.setRowCount(total)
        theme_colors = StateIndicatorColors.get_theme_colors(isDarkTheme())
        for i in range(total):
            state_item = QTableWidgetItem(new_states[i].state_name)
            if i >= len(self.last_states) or new_states[i].state_name != self.last_states[i].state_name:
                # See code.
                state_item.setBackground(QBrush(theme_colors["light"]))

            time_diff = now - new_states[i].trigger_time
            if time_diff > 999:
                time_diff = 999
            time_item = QTableWidgetItem("%.4f" % time_diff)

            # See code.
            trigger_color = None
            if i >= len(self.last_states) or new_states[i].trigger_time != self.last_states[i].trigger_time:
                # See code.
                trigger_color = self.get_state_trigger_color(new_states[i].state_name, new_states[i].trigger_time)
                time_item.setBackground(QBrush(trigger_color))

            value_item = QTableWidgetItem(str(new_states[i].value) if new_states[i].value is not None else "")
            if i >= len(self.last_states) or new_states[i].value != self.last_states[i].value:
                # （）
                if trigger_color is None:
                    trigger_color = self.get_state_trigger_color(new_states[i].state_name, new_states[i].trigger_time)
                value_item.setBackground(QBrush(trigger_color))

            self.table.setItem(i, 0, state_item)
            self.table.setItem(i, 1, time_item)
            self.table.setItem(i, 2, value_item)

        self.last_states = new_states


class TaskDisplay(TableWidget):
    _ROW_LABELS: tuple[str, str, str] = ('[触发器]', '[条件集]', '[持续时间]')

    @classmethod
    def _default_rows(cls) -> list[list[str]]:
        return [[gt(label), '/'] for label in cls._ROW_LABELS]

    @classmethod
    def _data_rows(cls, trigger: str, states: str, past_time: str) -> list[list[str]]:
        labels = [gt(label) for label in cls._ROW_LABELS]
        return [
            [labels[0], trigger],
            [labels[1], states],
            [labels[2], past_time],
        ]

    def __init__(self, ctx: ZContext, parent=None):
        TableWidget.__init__(self, parent=parent)

        self.ctx: ZContext = ctx

        self.setBorderVisible(True)
        self.setBorderRadius(8)

        self.setWordWrap(True)

        self.setRowCount(3)
        self.setColumnCount(2)

        self.setColumnWidth(0, 100)
        self.setColumnWidth(1, 220)

        self.horizontalHeader().hide()
        self.verticalHeader().hide()

        # See code.
        self.verticalScrollBar().setVisible(False)
        self.horizontalScrollBar().setVisible(False)

        data = self._default_rows()

        for i, row in enumerate(data):
            for col in range(2):
                self.setItem(i, col, QTableWidgetItem(row[col]))

        # See code.
        self.adjustTableHeight()

        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._update_display)

    def set_update_display(self, to_update: bool) -> None:
        if to_update:
            self.update_timer.start(100)
        else:
            self.update_timer.stop()

    def _update_display(self) -> None:
        auto_op = self.ctx.auto_battle_context.auto_op
        if auto_op is None or not auto_op.is_running:
            data = self._default_rows()

            for i, row in enumerate(data):
                for col in range(2):
                    self.setItem(i, col, QTableWidgetItem(row[col]))

            return

        info = auto_op.current_execution_info
        executor = auto_op.running_executor
        now = time.time()

        if info is None or executor is None:
            return

        # See code.
        trigger_time = executor.trigger_time
        past_time = str(round(now - trigger_time, 4))
        states = info.expr_display

        data = self._data_rows(info.trigger_display, states, past_time)

        for i, row in enumerate(data):
            for col in range(2):
                self.setItem(i, col, QTableWidgetItem(row[col]))

    def adjustTableHeight(self):
        total_height = 0
        for i in range(self.rowCount()):
            total_height += self.rowHeight(i)
        self.setFixedHeight(total_height+4)

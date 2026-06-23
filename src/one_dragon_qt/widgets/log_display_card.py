from collections import deque
import logging
from PySide6.QtCore import Signal, QObject, QTimer, QEvent
from PySide6.QtGui import QMouseEvent
from qfluentwidgets import PlainTextEdit, isDarkTheme
from one_dragon.utils.log_utils import log as od_log
from one_dragon.yolo.log_utils import log as yolo_log
import re

class LogSignal(QObject):
    new_log = Signal(str)

class LogReceiver(logging.Handler):
    def __init__(self):
        super().__init__()
        # See code.
        self.log_list: deque[str] = deque(maxlen=64)  
        # See code.
        self.new_logs: list[str] = []
        # See code.
        self.update = False 

    def emit(self, record):
        """Add new log record to log queue"""
        # See code.
        if not self.update:
            return
        msg = self.format(record)
        self.log_list.append(msg)
        self.new_logs.append(msg)

    def get_new_logs(self) -> list[str]:
        """Get new logs"""
        new_logs = self.new_logs.copy()
        self.new_logs.clear()
        return new_logs

    def clear_logs(self):
        """Clear log queue"""
        self.log_list.clear()
        self.new_logs.clear()


class LogDisplayCard(PlainTextEdit):
    userWheelScroll = Signal()

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        # See code.
        self.setReadOnly(True)

        # See code.
        self.init_color()  

        # See code.
        self.receiver = LogReceiver()
        od_log.addHandler(self.receiver)
        yolo_log.addHandler(self.receiver)

        # See code.
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_logs)

        # See code.
        self.scroll_reset_timer = QTimer(self)
        self.scroll_reset_timer.setSingleShot(True)
        self.scroll_reset_timer.timeout.connect(self._enable_auto_scroll)

        self._mouse_button_down = False
        self.userWheelScroll.connect(self._on_user_wheel_scroll)
        self.verticalScrollBar().valueChanged.connect(self.handle_scroll_change)

        # See code.
        self.auto_scroll = False

        # ()
        self.update_frequency = 100 

        # See code.
        self.is_running = False  

        # See code.
        self.is_pause = False

        # See code.
        self.setMaximumBlockCount(192)

    def init_color(self):
        """Set log highlight colors for the current theme."""
        if isDarkTheme():
            self._color = '#00D9A3'  # bracket content (dark)
            self._error_color = '#FF6B6B'  # error keywords (dark)
        else:
            self._color = '#00A064'  # bracket content (light)
            self._error_color = '#E74C3C'  # error keywords (light)

    def start(self, clear_log: bool = False):
        """Start log display"""
        if clear_log:
            self.receiver.clear_logs()
            self.clear()
        self.init_color()
        self.receiver.update = True
        if not self.is_running:
            self.is_running = True
        if not self.is_pause:
            self.receiver.clear_logs()
            self.clear()
        self.auto_scroll = True
        self.update_timer.start(self.update_frequency)

    def pause(self):
        """Stop log display"""
        if self.is_running:
            self.is_running = False
        self.is_pause = True
        self.auto_scroll = False
        self.update_timer.stop()
        self.scroll_reset_timer.stop()
        self.receiver.update = False

    def stop(self):
        """Stop log display"""
        if self.is_running:
            self.is_running = False
        if self.is_pause:
            self.is_pause = False
        self.auto_scroll = False
        self.update_timer.stop()
        self.scroll_reset_timer.stop()
        self.update_logs()  # See code.
        self.receiver.update = False

    def update_logs(self) -> None:
        """Update log display area"""
        new_logs = self.receiver.get_new_logs()
        # See code.
        if len(new_logs) != 0:
            formatted_logs = self._format_logs(new_logs)  
            self.appendHtml(formatted_logs)
        if self.auto_scroll:
            self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())  # See code.

    def mousePressEvent(self, event: QMouseEvent):
        """Handle mouse press event"""
        self._mouse_button_down = True
        self.auto_scroll = False
        super().mousePressEvent(event)
        self.scroll_reset_timer.stop()

    def mouseReleaseEvent(self, event: QMouseEvent):
        """Handle mouse release event"""
        self._mouse_button_down = False
        super().mouseReleaseEvent(event)
        self.scroll_reset_timer.start(15000)  # 15

    def _on_user_wheel_scroll(self):
        """Handle user wheel scroll event"""
        self.auto_scroll = False
        self.scroll_reset_timer.start(15000)  # 15

    def _enable_auto_scroll(self):
        """Resume auto-scroll after user scrolls for a period"""
        if self.is_running and not self.is_pause and not self.textCursor().hasSelection():
            self.auto_scroll = True

    def handle_scroll_change(self, value: int):
        """Handle scrollbar value change event"""
        if self._mouse_button_down:  # ，
            return

        scrollbar = self.verticalScrollBar()
        is_at_bottom = scrollbar.value() == scrollbar.maximum()
        is_scrollable = scrollbar.maximum() > scrollbar.minimum()

        if not self.auto_scroll: 
            if is_at_bottom and is_scrollable:
                if self.is_running and not self.is_pause:
                    self.auto_scroll = True
                self.scroll_reset_timer.stop()

    def eventFilter(self, obj, event: QEvent):
        if event.type() == QEvent.Type.Wheel:
            self.userWheelScroll.emit()
        return super().eventFilter(obj, event)

    def _format_logs(self, log_list: list[str]) -> str:
        """Format logs"""
        formatted_logs = []
        formatted_log = ""

        for log_item in log_list:
            formatted_log = log_item
            
            # 1.
            error_keywords = ['失败', '错误', '异常', '警告', 'ERROR', 'WARNING', 'FAIL', 'Exception', 'Error']
            for keyword in error_keywords:
                if keyword in formatted_log:
                    formatted_log = formatted_log.replace(
                        keyword, 
                        f'<span style="color: {self._error_color}; font-weight: bold;">{keyword}</span>'
                    )
            
            # 2. (HTML)
            if '[' in log_item and ']' in log_item:
                # ，HTML

                pattern = r'\[([^\]]+)\]'
                
                def replace_brackets(match):
                    content = match.group(1)
                    # HTML()
                    if '<span' in content or '</span>' in content:
                        return match.group(0)  # See code.
                    return f'[<span style="color: {self._color};">{content}</span>]'
                
                formatted_log = re.sub(pattern, replace_brackets, formatted_log)
                
            formatted_logs.append(formatted_log)

        # See code.
        if len(log_list) <= 1:
            return formatted_log
        else:
            return '<br>'.join(formatted_logs)

from PySide6.QtCore import QTimer
from qfluentwidgets import DisplayLabel, LargeTitleLabel, MessageBoxBase, SubtitleLabel

from one_dragon.utils.i18_utils import get_default_lang, gt
from one_dragon.i18n import Lng


class WelcomeDialog(MessageBoxBase):
    """Welcome dialog shown on first run"""

    def __init__(self, parent=None, title=gt(Lng.UI_WELCOME_TO_ONEDRAGON)):
        super().__init__(parent)

        self.cancelButton.hide()
        self.yesButton.setText(f"{gt(Lng.UI_OK)} (5s)")
        self.yesButton.setEnabled(False)

        self.titleLabel = SubtitleLabel(gt(title))
        self.viewLayout.addWidget(self.titleLabel)

        default_lang = get_default_lang()
        if default_lang == 'zh':
            content_label = DisplayLabel(self)
            content_label.setText("本软件完全<font color='red'>开源 免费</font><br>\n不要在<font color='red'>第三方渠道</font>购买<br>\n谨防<font color='red'>诈骗 盗号</font>")
        elif default_lang == 'th':
            content_label = DisplayLabel(self)
            content_label.setText("ซอฟต์แวร์นี้<font color='red'>โอเพนซอร์สและใช้ฟรี</font>ทั้งหมด<br>\nอย่าซื้อจาก<font color='red'>ช่องทางบุคคลที่สาม</font><br>\nระวัง<font color='red'>การหลอกลวงและการขโมยบัญชี</font>")
        else:
            content_label = LargeTitleLabel(self)
            content_label.setText("This software is completely <font color='red'>Open Source and Free</font><br>\nDo not purchase from <font color='red'>Third-party Channels</font><br>\nBeware of <font color='red'>Scams and Account Theft</font>")
        self.viewLayout.addWidget(content_label)

        self._setup_buttons()
        self._start_countdown()

    def _setup_buttons(self):
        """Set up button layout, to be implemented by subclasses"""
        pass

    def _start_countdown(self):
        """Start the countdown"""
        self.countdown_value = 5
        self.countdown_timer = QTimer(self)
        self.countdown_timer.setInterval(1000)  # 1
        self.countdown_timer.timeout.connect(self._update_countdown)
        self.countdown_timer.start()

    def _update_countdown(self):
        """Update the countdown on the confirm button"""
        self.countdown_value -= 1
        if self.countdown_value > 0:
            self.yesButton.setText(f"{gt(Lng.UI_OK)} ({self.countdown_value}s)")
        else:
            self.yesButton.setText(gt(Lng.UI_OK))
            self.yesButton.setEnabled(True)
            self.countdown_timer.stop()

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout
from qfluentwidgets import FluentIconBase, FluentStyleSheet, SettingCard
from qfluentwidgets.components.settings.setting_card import SettingIconWidget

from one_dragon.utils.i18_utils import gt
from one_dragon_qt.utils.layout_utils import IconSize, Margins


class SettingCardBase(SettingCard):

    def __init__(self, icon: str | QIcon | FluentIconBase, title, content=None,
                 icon_size: IconSize = IconSize(16, 16),
                 margins: Margins = Margins(16, 16, 0, 16),
                 parent=None):
        QFrame.__init__(self, parent=parent)

        # See code.
        self.hBoxLayout = QHBoxLayout(self)
        self.vBoxLayout = QVBoxLayout()

        # See code.
        self.setFixedHeight(50)

        # See code.
        self.hBoxLayout.setSpacing(0)
        self.hBoxLayout.setContentsMargins(margins.left, 0, margins.right, 0)
        self.hBoxLayout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        # See code.
        self.vBoxLayout.setSpacing(0)
        self.vBoxLayout.setContentsMargins(0, 0, 0, 0)
        self.vBoxLayout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        # See code.
        self.titleLabel = QLabel(gt(title), self)
        self.contentLabel = QLabel(gt(content), self)

        # ，
        self.contentLabel.setMaximumWidth(500)

        # See code.
        self.contentLabel.setVisible(content is not None and len(content) > 0)

        # ，
        if icon:
            self.iconLabel = SettingIconWidget(icon, self)
            self.iconLabel.setFixedSize(icon_size.width, icon_size.height)
            self.hBoxLayout.addWidget(self.iconLabel, 0, Qt.AlignmentFlag.AlignLeft)

        # See code.
        self.hBoxLayout.addSpacing(margins.top)
        self.hBoxLayout.addLayout(self.vBoxLayout)
        self.vBoxLayout.addWidget(self.titleLabel, 0, Qt.AlignmentFlag.AlignLeft)
        self.vBoxLayout.addWidget(self.contentLabel, 0, Qt.AlignmentFlag.AlignLeft)
        self.hBoxLayout.addSpacing(margins.bottom)
        self.hBoxLayout.addStretch(1)

        # See code.
        self.contentLabel.setObjectName("contentLabel")
        FluentStyleSheet.SETTING_CARD.apply(self)

    def setContent(self, content: str):
        """Set the card content"""
        if content is not None:
            translated = gt(content)
            # fontMetrics，
            font_metrics = self.contentLabel.fontMetrics()
            max_width = self.contentLabel.maximumWidth()
            elided_text = font_metrics.elidedText(translated, Qt.TextElideMode.ElideRight, max_width)
            self.contentLabel.setText(elided_text)
            # See code.
            if font_metrics.horizontalAdvance(translated) > max_width:
                self.contentLabel.setToolTip(translated)
            else:
                self.contentLabel.setToolTip("")
        else:
            self.contentLabel.setText("")
            self.contentLabel.setToolTip("")
        self.contentLabel.setVisible(content is not None and len(content) > 0)  # See code.

    def setIconSize(self, width: int, height: int):
        """Set the fixed size of the icon"""
        if hasattr(self, "iconLabel"):  # iconLabel
            self.iconLabel.setFixedSize(width, height)

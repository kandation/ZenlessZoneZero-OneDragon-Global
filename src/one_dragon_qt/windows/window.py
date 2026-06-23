from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)
from qfluentwidgets import (
    FluentStyleSheet,
    InfoBar,
    InfoBarPosition,
    MSFluentWindow,
    NavigationBar,
    SplitTitleBar,
    isDarkTheme,
    qconfig,
)
from qfluentwidgets.common.animation import BackgroundAnimationWidget
from qfluentwidgets.components.widgets.frameless_window import FramelessWindow
from qfluentwidgets.window.stacked_widget import StackedWidget

from one_dragon_qt.utils.layout_utils import apply_shadow
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


# ( FluentWindowBase )
class PhosFluentWindowBase(BackgroundAnimationWidget, FramelessWindow):
    """Fluent window base class"""

    def __init__(self, parent=None):
        super().__init__(parent=parent)


# ( MSFluentWindow )
class PhosWindow(MSFluentWindow, PhosFluentWindowBase):

    def __init__(self, parent=None):

        # See code.
        self._isMicaEnabled = False

        self._lightBackgroundColor = QColor(248, 249, 252)
        self._darkBackgroundColor = QColor(39, 39, 39)

        # See code.
        PhosFluentWindowBase.__init__(self, parent=parent)

        # See code.
        self.hBoxLayout = QHBoxLayout(self)
        self.stackedWidget = PhosStackedWidget(self)
        self.navigationInterface = NavigationBar(self)
        self.areaWidget = QWidget()
        self.areaWidget.setObjectName("areaWidget")
        self.areaLayout = QHBoxLayout(self.areaWidget)

        # See code.
        self.hBoxLayout.addWidget(self.navigationInterface)
        self.hBoxLayout.addWidget(self.areaWidget)
        self.areaLayout.addWidget(self.stackedWidget)
        self.setTitleBar(PhosTitleBar(self))

        # See code.
        self.hBoxLayout.setSpacing(0)
        self.hBoxLayout.setContentsMargins(0, 0, 0, 0)
        self.hBoxLayout.setStretchFactor(self.areaWidget, 1)
        self.areaLayout.setContentsMargins(11, 32, 11, 0)
        self.titleBar.raise_()
        self.titleBar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)

        # See code.
        FluentStyleSheet.FLUENT_WINDOW.apply(self.stackedWidget)

        # See code.
        qconfig.themeChangedFinished.connect(self._onThemeChangedFinished)

    # See code.
    def _normalBackgroundColor(self):
        if isDarkTheme():
            return self._darkBackgroundColor
        else:
            return self._lightBackgroundColor

    # See code.
    def resizeEvent(self, e):
        self.titleBar.move(88, 0)
        self.titleBar.resize(self.width() - 88, self.titleBar.height())


class PhosTitleBar(SplitTitleBar):
    """
    One Dragon custom title bar

    Skips SplitTitleBar.__init__ to fully customize layout (icon, title, version number, feedback button).
    Note: If SplitTitleBar/TitleBar adds new attributes, they must be manually synchronized here.
    """

    def __init__(self, parent=None):
        # SplitTitleBar.__init__， TitleBar.__init__
        super(SplitTitleBar, self).__init__(parent)

        # See code.
        self.setFixedHeight(32)

        # See code.
        self.iconLabel = QLabel(self)
        self.iconLabel.setFixedSize(18, 18)
        self.hBoxLayout.insertSpacing(0, 0)
        self.hBoxLayout.insertWidget(
            1, self.iconLabel, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom
        )
        self.window().windowIconChanged.connect(self.setIcon)

        # See code.
        self.titleLabel = QLabel(self)
        self.titleLabel.setObjectName("titleLabel")
        self.hBoxLayout.insertWidget(
            2, self.titleLabel, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom
        )
        self.window().windowTitleChanged.connect(self.setTitle)

        # See code.
        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 0, 0, 0)

        self.launcherVersionButton = QPushButton(f"ⓘ {gt('Launcher version')} {gt('Unknown')}")
        self.launcherVersionButton.setObjectName("launcherVersionButton")
        self.launcherVersionButton.clicked.connect(lambda: self.copy_version(self.launcher_version))
        self.launcherVersionButton.setVisible(False)
        btn_layout.addWidget(
            self.launcherVersionButton,
            0,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom,
        )

        self.codeVersionButton = QPushButton(f"ⓘ {gt('Code Version')} {gt('Unknown')}")
        self.codeVersionButton.setObjectName("codeVersionButton")
        self.codeVersionButton.clicked.connect(lambda: self.copy_version(self.code_version))
        self.codeVersionButton.setVisible(False)
        btn_layout.addWidget(
            self.codeVersionButton,
            0,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom,
        )

        self.questionButton = QPushButton(f"ⓘ {gt('Feedback')}")
        self.questionButton.setObjectName("questionButton")
        self.questionButton.clicked.connect(self.open_github)
        btn_layout.addWidget(
            self.questionButton,
            0,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom,
        )

        self.hBoxLayout.insertLayout(4, btn_layout)

        self.issue_url: str = ""
        self.launcher_version: str = ""
        self.code_version: str = ""

        # See code.
        self._home_shadow_targets: list[QWidget] = [
            self.titleLabel,
            self.launcherVersionButton,
            self.codeVersionButton,
            self.questionButton,
            self.minBtn,
            self.maxBtn,
            self.closeBtn,
        ]
        self._is_home_mode: bool = False

        self.setProperty("homeMode", "false")

    def setIcon(self, icon: QIcon):
        self.iconLabel.setPixmap(icon.pixmap(18, 18))

    def setTitle(self, title: str):
        self.titleLabel.setText(title)

    def setLauncherVersion(self, version: str) -> None:
        """
        UI
        @param version: 
        @return:
        """
        self.launcher_version = version
        self.launcherVersionButton.setText(f"ⓘ {gt('Launcher version')} {version}")
        if version:
            self.launcherVersionButton.setVisible(True)

    def setCodeVersion(self, version: str) -> None:
        """
        UI
        @param version: 
        @return:
        """
        self.code_version = version
        self.codeVersionButton.setText(f"ⓘ {gt('Code Version')} {version}")
        if version:
            self.codeVersionButton.setVisible(True)

    def setInstallerVersion(self, version: str) -> None:
        """
        UI
        @param version: 
        @return:
        """
        self.launcher_version = version
        self.launcherVersionButton.setText(f"ⓘ {gt('Installer Version')} {version}")
        if version:
            self.launcherVersionButton.setVisible(True)

    def setVersion(self, version: str) -> None:
        """
        UI
        @param version: 
        @return:
        """
        self.launcher_version = version
        self.launcherVersionButton.setText(f"ⓘ {gt('Program version')} {version}")
        if version:
            self.launcherVersionButton.setVisible(True)

    def set_home_mode(self, enable: bool) -> None:
        """Home mode switch: select QSS rules via dynamic property homeMode, combined with shadow effects."""
        if enable:
            if not self._is_home_mode:
                self._is_home_mode = True
            self.setProperty("homeMode", "true")
            self.setStyleSheet(self.styleSheet())
            self._apply_home_shadows()
        else:
            if not self._is_home_mode:
                return
            self._is_home_mode = False
            self._clear_home_shadows()
            self.setProperty("homeMode", "false")
            self.setStyleSheet(self.styleSheet())

    def _apply_home_shadows(self) -> None:
        """Add hard shadows to text and buttons in the home page title bar to improve readability on poster backgrounds."""
        for widget in self._home_shadow_targets:
            apply_shadow(widget, offset_x=1, offset_y=1)

    def _clear_home_shadows(self) -> None:
        """Clear shadow effects from the home page title bar."""
        for widget in self._home_shadow_targets:
            widget.setGraphicsEffect(None)

    # GitHub
    def open_github(self):
        url = QUrl(self.issue_url)
        QDesktopServices.openUrl(url)

    def copy_version(self, text: str):
        """
        @return:
        """
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        InfoBar.success(
            title=gt(Lng.UI_K_394E264409),
            content="",
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP_RIGHT,
            duration=2000,
            parent=self.window(),
        ).setCustomBackgroundColor("white", "#202020")


class PhosStackedWidget(StackedWidget):
    """Stacked widget"""

    currentChanged = Signal(int)
    beforeCurrentChanged = Signal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent=parent)

    def setCurrentWidget(self, widget, popOut=True):
        if isinstance(widget, QAbstractScrollArea):
            widget.verticalScrollBar().setValue(0)
        old_idx = self.view.currentIndex()
        new_idx = self.view.indexOf(widget)
        if old_idx != new_idx:
            self.beforeCurrentChanged.emit(old_idx, new_idx)
        self.view.setCurrentWidget(widget, duration=0)

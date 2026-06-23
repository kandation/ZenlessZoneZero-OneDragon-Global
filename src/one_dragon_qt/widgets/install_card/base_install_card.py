from PySide6.QtCore import Signal, QThread
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget
from qfluentwidgets import FluentIcon, PrimaryPushButton
from typing import Optional, Callable, Tuple, List

from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon_qt.widgets.setting_card.multi_push_setting_card import MultiPushSettingCard
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng


class InstallRunner(QThread):
    progress_changed = Signal(float, str)
    finished = Signal(bool, str)

    def __init__(self, method: Callable[[Callable[[float, str], None]], Tuple[bool, str]]):
        super().__init__()
        self.method: Callable[[Callable[[float, str], None]], Tuple[bool, str]] = method

    def run(self):
        """
        Run and finally send end signal
        :return:
        """
        result = self.method(self.progress_callback)
        self.finished.emit(result[0], result[1])

    def progress_callback(self, progress: float, message: str) -> None:
        """
        :param progress:  0~1 
        :param message: 
        :return:
        """
        self.progress_changed.emit(progress, message)


class DisplayChecker(QThread):

    finished = Signal(QIcon, str)

    def __init__(self, method: Callable[[], Tuple[QIcon, str]]):
        super().__init__()

        self.method: Callable[[], Tuple[QIcon, str]] = method

    def run(self):
        """
        Run and finally send end signal
        :return:
        """
        result = self.method()
        if result is not None:
            self.finished.emit(result[0], result[1])


class BaseInstallCard(MultiPushSettingCard):

    progress_changed = Signal(float, str)
    finished = Signal(bool)

    def __init__(self,
                 ctx: OneDragonEnvContext,
                 title_cn: str,
                 install_method: Callable[[Callable[[float, str], None]], Tuple[bool, str]],
                 install_btn_icon: FluentIcon = FluentIcon.DOWN,
                 install_btn_text_cn: str = '默认安装',
                 content_cn: str = '未安装',
                 left_widgets: List[QWidget] = None,
                 parent=None
                 ):
        self.ctx: OneDragonEnvContext = ctx
        self.title: str = gt(title_cn)

        btn_list = []
        if left_widgets is not None:
            for left_widget in left_widgets:
                btn_list.append(left_widget)

        self.install_btn = PrimaryPushButton(install_btn_icon, gt(install_btn_text_cn))
        self.install_btn.clicked.connect(self.start_progress)
        btn_list.append(self.install_btn)

        self.install_runner = InstallRunner(install_method)
        self.install_runner.progress_changed.connect(self.update_progress)
        self.install_runner.finished.connect(self.on_progress_done)

        self.display_checker = DisplayChecker(self.get_display_content)
        self.display_checker.finished.connect(self.update_display)

        MultiPushSettingCard.__init__(
            self,
            btn_list=btn_list,
            icon=FluentIcon.INFO,
            title=self.title,
            content=gt(content_cn),
            parent=parent
        )

    def start_progress(self) -> None:
        """
        Start running
:return:
        """
        if self.install_runner.isRunning():
            log.warning(*log_nt("I know you're anxious but hold on, running now"))
            return
        self.install_btn.setDisabled(True)
        self.install_runner.start()

    def update_progress(self, progress: float, message: str) -> None:
        """
        :param progress: 
        :param message: 
        :return:
        """
        self.progress_changed.emit(progress, message)
        self.setContent(message)

    def on_progress_done(self, success: bool, msg: str) -> None:
        """
        Callback for installation completion, sends finish signal
:return:
        """
        if success:
            self.progress_changed.emit(100, None)
        else:
            self.progress_changed.emit(0, None)
        self.install_btn.setEnabled(True)
        self.finished.emit(success)
        self.after_progress_done(success, msg)

    def after_progress_done(self, success: bool, msg: str) -> None:
        """
        Callback for installation completion, implemented by subclasses
:param success: Whether successful
:param msg: Information message
:return:
        """
        pass

    def check_and_update_display(self) -> None:
        """
        Check status and update display
:return:
        """
        if self.display_checker.isRunning():
            log.warning(*log_nt("I know you're anxious but hold on, running now"))
            return
        self.setContent(gt(Lng.UI_CHECKING))
        self.display_checker.start()

    def get_display_content(self) -> Tuple[QIcon, str]:
        """
        Get the status to display, implemented by subclasses
:return: Icon and text to display
        """
        pass

    def update_display(self, icon: Optional[QIcon], message: str):
        """
        :param icon: 
        :param message: 
        :return:
        """
        if message is not None:
            self.setContent(message)
        if icon is not None:
            self.iconLabel.setIcon(icon)

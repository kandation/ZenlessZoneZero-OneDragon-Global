from PySide6.QtCore import Signal, QThread
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QAbstractButton
from qfluentwidgets import SettingCard, FluentIconBase, PrimaryPushButton
from typing import Union, Optional, List

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.base.web.common_downloader import CommonDownloaderParam, CommonDownloader
from one_dragon.base.web.zip_downloader import ZipDownloader
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon_qt.widgets.combo_box import ComboBox
from one_dragon_qt.widgets.setting_card.multi_push_setting_card import MultiPushSettingCard
from one_dragon.i18n import Lng


class DownloadRunner(QThread):
    finished = Signal(bool, str)

    def __init__(
            self,
            ctx: OneDragonContext,
            downloader: CommonDownloader,
    ):
        super().__init__()
        self.ctx: OneDragonContext = ctx
        self.downloader: CommonDownloader = downloader
        self.progress_signal: dict[str, str | None] = {'signal': None}

    def run(self):
        """
        Run and finally send end signal
        :return:
        """
        try:
            result = self.downloader.download(
                ghproxy_url=self.ctx.env_config.gh_proxy_url if self.ctx.env_config.is_gh_proxy else None,
                proxy_url=self.ctx.env_config.personal_proxy if self.ctx.env_config.is_personal_proxy else None,
                skip_if_existed=False,
                progress_signal=self.progress_signal
            )
        except Exception:
            result = False

        if result:
            message = '下载资源成功'
        else:
            if self.progress_signal.get('signal') == 'cancel':
                message = '下载已取消'
            else:
                message = '下载资源失败 请尝试更换代理'

        self.finished.emit(result, message)

    def cancel(self):
        """
        Cancel download
        :return:
        """
        self.progress_signal['signal'] = 'cancel'


class CommonDownloaderSettingCard(MultiPushSettingCard):

    value_changed = Signal(int, object)

    def __init__(
            self,
            ctx: OneDragonContext,
            icon: Union[str, QIcon, FluentIconBase],
            title: str,
            content=None,
            extra_btn_list: List[QAbstractButton] = None,
            parent=None
    ):

        """
        :param ctx: 
        :param icon: 
        :param title:  
        :param content:  
        :param extra_btn_list: 
        :param parent: parent
        """
        self.combo_box = ComboBox()
        self.last_index: int = -1  # See code.

        self.combo_box.currentIndexChanged.connect(self.on_index_changed)

        self.download_btn = PrimaryPushButton(text=gt(Lng.UI_K_F26EF91424))
        self.download_btn.clicked.connect(self._on_download_click)

        self.cancel_btn = PrimaryPushButton(text=gt(Lng.UI_CANCEL))
        self.cancel_btn.clicked.connect(self._on_cancel_click)
        self.cancel_btn.setVisible(False)  # See code.

        btn_list = [self.combo_box, self.download_btn, self.cancel_btn]
        if extra_btn_list is not None:
            btn_list.extend(extra_btn_list)

        MultiPushSettingCard.__init__(
            self,
            btn_list=btn_list,
            icon=icon,
            title=title,
            content=content,
            parent=parent
        )

        self.ctx: OneDragonContext = ctx
        self.downloader: Optional[CommonDownloader] = None
        self.download_runner: Optional[DownloadRunner] = None

    def set_options_by_list(self, options: List[ConfigItem]) -> None:
        """
        :param options:
        :return:
        """
        self.combo_box.setCurrentIndex(-1)
        self.combo_box.clear()
        for opt_item in options:
            self.combo_box.addItem(opt_item.ui_text, userData=opt_item.value)

    def _get_downloader_param(self, index: int | None = None) -> CommonDownloaderParam:
        """
        Get downloader parameters
        :param index: Selected index, if None use current selected index
        :return: Downloader parameters
        """
        if index is None:
            index = self.combo_box.currentIndex()
        return self.combo_box.itemData(index)

    def _create_downloader(self) -> CommonDownloader:
        """
        Create downloader object, subclasses can override this method to create different types of downloaders
        :return: Downloader object
        """
        param = self._get_downloader_param()
        return CommonDownloader(param=param)

    def _update_downloader_and_runner(self) -> None:
        """
        Update downloader and runner thread object
        Always recreate the downloader to ensure latest parameters and status
        :return:
        """
        # See code.
        self.downloader = self._create_downloader()

        # ， downloader；
        if self.download_runner is not None:
            self.download_runner.downloader = self.downloader
        else:
            # See code.
            self.download_runner = DownloadRunner(self.ctx, self.downloader)
            self.download_runner.finished.connect(self._on_download_finish)

    def on_index_changed(self, index: int) -> None:
        """
        :param index:
        :return:
        """
        if index == self.last_index:  # See code.
            return
        self.last_index = index

        self._update_downloader_and_runner()
        self.check_and_update_display()

        param: CommonDownloaderParam = self._get_downloader_param(index)
        self.value_changed.emit(index, param)

    def setContent(self, content: str) -> None:
        """
        :param content:  
        :return:
        """
        SettingCard.setContent(self, gt(content))

    def set_value_by_save_file_name(self, save_file_name: str) -> None:
        """
        :param save_file_name: 
        :return:
        """
        for idx, item in enumerate(self.combo_box.items):
            if item.userData.save_file_name == save_file_name:
                self.combo_box.setCurrentIndex(idx)
                return

    def getValue(self):
        return self.combo_box.itemData(self.combo_box.currentIndex())

    def check_and_update_display(self) -> None:
        """
        Check and update display status
        Set enable/disable state of each button based on downloader status and download task running status
        """
        is_running = self.download_runner is not None and self.download_runner.isRunning()
        is_downloaded = self.downloader is not None and self.downloader.is_file_existed()

        # ：
        self.combo_box.setDisabled(is_running)

        # ：
        self.download_btn.setDisabled(is_running or is_downloaded)
        if is_running:
            self.download_btn.setText(gt(Lng.UI_DOWNLOADING))
        elif is_downloaded:
            self.download_btn.setText(gt(Lng.UI_DOWNLOADED))
        else:
            self.download_btn.setText(gt(Lng.UI_K_F26EF91424))  # ：
        self.cancel_btn.setVisible(is_running)
        self.cancel_btn.setEnabled(is_running)

    def _on_download_click(self) -> None:
        """
        Handle download button click event
        """
        if self.download_runner is None:
            log.warning(*log_nt('No resource selected'))
            return
        if self.download_runner.isRunning():
            log.warning(*log_nt("I know you're anxious but hold on, running now"))
            return

        # See code.
        self.download_runner.progress_signal['signal'] = None

        # UI
        self.download_runner.start()
        self.check_and_update_display()

    def _on_cancel_click(self) -> None:
        """
        Handle cancel button click event
        """
        if self.download_runner is None:
            log.warning(*log_nt('No resource selected'))
            return
        if not self.download_runner.isRunning():
            log.warning(*log_nt('No download tasks currently running'))
            return

        # See code.
        self.download_runner.cancel()
        log.info(*log_nt('Cancelling download...'))

        # UI：，
        self.download_btn.setText(gt(Lng.UI_K_93A422508A))
        self.cancel_btn.setDisabled(True)

    def _on_download_finish(self, result, message):
        """
        :param result: 
        :param message:
        """
        log.info(message)
        self.check_and_update_display()


class ZipDownloaderSettingCard(CommonDownloaderSettingCard):

    def __init__(
            self,
            ctx: OneDragonContext,
            icon: Union[str, QIcon, FluentIconBase],
            title: str,
            content=None,
            extra_btn_list: List[QAbstractButton] = None,
            parent=None
    ):
        CommonDownloaderSettingCard.__init__(
            self,
            ctx=ctx,
            icon=icon,
            title=title,
            content=content,
            extra_btn_list=extra_btn_list,
            parent=parent
        )

    def _create_downloader(self) -> ZipDownloader:
        """
        Zip 
        :return: Zip
        """
        param = self._get_downloader_param()
        return ZipDownloader(param=param)

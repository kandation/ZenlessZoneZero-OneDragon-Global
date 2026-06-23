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
        运行 最后发送结束信号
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
        取消下载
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
        :param ctx: 上下文
        :param icon: 左边显示的图标
        :param title: 左边的标题 中文
        :param content: 左侧的详细文本 中文
        :param extra_btn_list: 在最右边额外显示的组件
        :param parent: 组件的parent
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
        设置选项
        :param options:
        :return:
        """
        self.combo_box.setCurrentIndex(-1)
        self.combo_box.clear()
        for opt_item in options:
            self.combo_box.addItem(opt_item.ui_text, userData=opt_item.value)

    def _get_downloader_param(self, index: int | None = None) -> CommonDownloaderParam:
        """
        获取下载器参数
        :param index: 选择的下标，如果为 None 则使用当前选中的下标
        :return: 下载器参数
        """
        if index is None:
            index = self.combo_box.currentIndex()
        return self.combo_box.itemData(index)

    def _create_downloader(self) -> CommonDownloader:
        """
        创建下载器对象，子类可以重写此方法来创建不同类型的下载器
        :return: 下载器对象
        """
        param = self._get_downloader_param()
        return CommonDownloader(param=param)

    def _update_downloader_and_runner(self) -> None:
        """
        更新下载器和运行线程对象
        总是重新创建下载器以确保使用最新的参数和状态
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
        值发生改变时 往外发送信号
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
        更新左侧详细文本
        :param content: 文本 中文
        :return:
        """
        SettingCard.setContent(self, gt(content))

    def set_value_by_save_file_name(self, save_file_name: str) -> None:
        """
        设置值
        :param save_file_name: 保存文件名称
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
        检查并更新显示状态
        根据下载器状态和下载任务运行状态来设置各个按钮的启用/禁用状态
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
        处理下载按钮点击事件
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
        处理取消按钮点击事件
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
        处理下载完成事件
        :param result: 下载是否成功
        :param message: 结果消息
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
        创建 Zip 下载器对象
        :return: Zip 下载器对象
        """
        param = self._get_downloader_param()
        return ZipDownloader(param=param)

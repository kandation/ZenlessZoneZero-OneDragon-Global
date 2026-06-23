from qfluentwidgets import FluentIcon, FluentThemeColor, PushButton, HyperlinkButton
from typing import List, Callable, Tuple, Optional

from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon_qt.widgets.install_card.base_install_card import BaseInstallCard
from one_dragon.utils import app_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng


class AllInstallCard(BaseInstallCard):

    def __init__(self, ctx: OneDragonEnvContext, install_cards: List[BaseInstallCard]):
        self.install_cards: List[BaseInstallCard] = install_cards  # See code.
        self.installing_idx: int = -1  # See code.

        for card in self.install_cards:
            card.finished.connect(self.on_install_done)

        guide_btn = HyperlinkButton(
            url=ctx.project_config.quick_start_link,
            text=gt(Lng.UI_INSTALLATION_GUIDE)
        )

        self.run_btn = PushButton(text=gt(Lng.UI_LAUNCH_ONEDRAGON))
        self.run_btn.clicked.connect(self._on_run_clicked)

        BaseInstallCard.__init__(
            self,
            ctx=ctx,
            title_cn=Lng.UI_K_A8B0C20416,
            content_cn='请先查看安装指南再继续',
            install_method=self.install_all,
            install_btn_text_cn='一键安装',
            left_widgets=[guide_btn, self.run_btn]
        )

    def install_all(self, progress_callback: Optional[Callable[[float, str], None]]) -> Tuple[bool, str]:
        """
        按顺序进行安装
        :return:
        """
        log.info(*log_nt('One-click install start'))
        self.update_display(None, gt(Lng.UI_K_231FD676EA))
        self.installing_idx = 0
        self._progress_callback = progress_callback  # See code.
        if progress_callback is not None:
            progress_callback(self.installing_idx / len(self.install_cards), gt(Lng.UI_K_231FD676EA))
        self.install_cards[self.installing_idx].start_progress()
        return True, '成功'

    def on_progress_done(self, success: bool, msg: str) -> None:
        """
        install_all后就会触发 由于要等待子任务运行 这里不做任何处理
        运行结果在 on_install_done 中抛出事件
        :return:
        """
        pass

    def on_install_done(self, success: bool) -> None:
        """
        一个成功安装后的回调
        :param success:
        :return:
        """
        if self.installing_idx == -1:  # See code.
            return
        if not success:  # See code.
            self.update_display(None,
                                f"{gt(Lng.UI_K_6F5B5EE24A)} {self.install_cards[self.installing_idx].title}")
            self.installing_idx = -1
            self._progress_callback = None
            self.finished.emit(False)
        else:
            log.info(*log_nt('One-click install next'))
            self.installing_idx += 1
            # See code.
            if hasattr(self, '_progress_callback') and self._progress_callback is not None:
                self._progress_callback(self.installing_idx / len(self.install_cards), gt(Lng.UI_K_231FD676EA))
            if self.installing_idx < len(self.install_cards):
                self.install_cards[self.installing_idx].start_progress()
            else:
                self.update_display(FluentIcon.INFO.icon(color=FluentThemeColor.DEFAULT_BLUE.value),
                                    gt(Lng.UI_K_811F543FD4))
                self._progress_callback = None
                self.finished.emit(True)

    def _on_run_clicked(self) -> None:
        """
        启动一条龙脚本
        :return:
        """
        log.info(*log_nt('Starting... about 10+ seconds'))
        app_utils.start_one_dragon(restart=True)

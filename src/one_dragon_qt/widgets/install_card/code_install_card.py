from PySide6.QtGui import QIcon
from qfluentwidgets import FluentIcon, FluentThemeColor
from typing import Tuple

from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon.envs.env_config import GitBranchEnum
from one_dragon_qt.widgets.combo_box import ComboBox
from one_dragon_qt.widgets.install_card.base_install_card import BaseInstallCard
from one_dragon.utils.i18_utils import gt
from one_dragon.i18n import Lng


class CodeInstallCard(BaseInstallCard):

    def __init__(self, ctx: OneDragonEnvContext, parent=None):

        self.git_branches = [opt.value for opt in GitBranchEnum]
        self.git_branch_opt = ComboBox()
        self.git_branch_opt.set_items(self.git_branches)
        self.git_branch_opt.init_with_value(ctx.env_config.git_branch)
        self.git_branch_opt.currentIndexChanged.connect(self.on_git_branch_changed)

        BaseInstallCard.__init__(
            self,
            ctx=ctx,
            title_cn=Lng.UI_K_C6554293BD,
            install_method=ctx.git_service.fetch_latest_code,
            install_btn_icon=FluentIcon.SYNC,
            install_btn_text_cn=Lng.UI_K_E360A4CB7C,
            parent=parent,
            left_widgets=[self.git_branch_opt]
        )

        self.updated: bool = False  # See code.

    def on_git_branch_changed(self, index: int) -> None:
        self.ctx.env_config.git_branch = self.git_branches[index].value
        self.check_and_update_display()

    def after_progress_done(self, success: bool, msg: str) -> None:
        """
        Callback for installation completion, implemented by subclasses
:param success: Whether successful
:param msg: Information message
:return:
        """
        if success:
            self.check_and_update_display()
            self.updated = True
        else:
            msg = msg + ' 可考虑设置-脚本环境-代码源选择Gitee 但不能保证是最新版本'
            self.update_display(FluentIcon.INFO.icon(color=FluentThemeColor.RED.value), gt(msg))

    def get_display_content(self) -> Tuple[QIcon, str]:
        """
        Get the status to display, implemented by subclasses
:return: Icon and text to display
        """
        current_branch = self.ctx.git_service.get_current_branch()
        if current_branch is None:
            return FluentIcon.INFO.icon(color=FluentThemeColor.RED.value), gt(Lng.UI_CODE_NOT_SYNCED)
        elif current_branch != self.ctx.env_config.git_branch:
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.GOLD.value)
            msg = f"{gt(Lng.UI_CURRENT_BRANCH)}: {current_branch}; {gt(Lng.UI_RECOMMENDED_BRANCH)}: {self.ctx.env_config.git_branch}; {gt(Lng.UI_NO_AUTO_SYNC)}"
            return icon, msg
        else:
            latest, msg = self.ctx.git_service.is_current_branch_latest()
            if latest:
                icon = FluentIcon.INFO.icon(color=FluentThemeColor.DEFAULT_BLUE.value)
                msg = f"{gt(Lng.UI_CODE_SYNCED)}" + ' ' + current_branch
            else:
                icon = FluentIcon.INFO.icon(color=FluentThemeColor.GOLD.value)

            if self.updated:
                msg += ' ' + gt(Lng.UI_RESTART_REQUIRED_AFTER_UPDATE_IF_UNABLE_TO_RUN_T)

            return icon, msg

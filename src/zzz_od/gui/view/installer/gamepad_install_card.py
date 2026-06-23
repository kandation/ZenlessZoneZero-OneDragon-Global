import os
from PySide6.QtGui import QIcon
from qfluentwidgets import FluentIcon, FluentThemeColor
from typing import Tuple, Optional, Callable

from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon_qt.widgets.install_card.base_install_card import BaseInstallCard
from one_dragon.utils import cmd_utils, os_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng


class GamepadInstallCard(BaseInstallCard):

    def __init__(self, ctx: OneDragonEnvContext, parent=None):
        self.ctx: OneDragonEnvContext = ctx
        BaseInstallCard.__init__(
            self,
            ctx=ctx,
            title_cn=Lng.UI_K_E6EBBE2DA6,
            install_method=self.install_requirements,
            parent=parent
        )

    def after_progress_done(self, success: bool, msg: str) -> None:
        """
        Callback for installation completion, implemented by subclasses
:param success: Whether successful
:param msg: Information message
:return:
        """
        if success:
            self.check_and_update_display()
        else:
            self.update_display(FluentIcon.INFO.icon(color=FluentThemeColor.RED.value), gt(msg))

    def get_display_content(self) -> Tuple[QIcon, str]:
        """
        Get the status to display, implemented by subclasses
:return: Icon and text to display
        """
        if not self.ctx.env_config.uv_path:
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.GOLD.value)
            msg = gt(Lng.UI_K_320BFDB875)
        elif not self.ctx.python_service.uv_check_sync_status(groups=['gamepad']):
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.GOLD.value)
            msg = gt(Lng.UI_K_EF9B34E968)
        else:
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.DEFAULT_BLUE.value)
            msg = f"{gt(Lng.UI_K_9D5BF2A10A)}"

        return icon, msg

    def install_requirements(self, progress_callback: Optional[Callable[[float, str], None]]) -> Tuple[bool, str]:
        """
        Install dependencies
:return:
        """
        progress_callback(-1, '正在安装...安装过程可能需要安装驱动 正常安装即可')
        if not self.ctx.env_config.uv_path:
            return False, '未配置UV'
        success, msg = self.ctx.python_service.uv_sync(progress_callback, groups=['gamepad'])
        return success, msg

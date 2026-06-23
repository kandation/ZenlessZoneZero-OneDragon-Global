import os
from PySide6.QtGui import QIcon
from qfluentwidgets import FluentIcon, FluentThemeColor
from typing import Optional, Tuple

from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon.envs.env_config import DEFAULT_UV_PATH
from one_dragon_qt.widgets.install_card.wtih_existed_install_card import WithExistedInstallCard
from one_dragon.utils.i18_utils import gt
from one_dragon.i18n import Lng


class UVInstallCard(WithExistedInstallCard):
    def __init__(self, ctx: OneDragonEnvContext):
        WithExistedInstallCard.__init__(
            self,
            ctx=ctx,
            title_cn='UV',
            install_method=ctx.python_service.install_default_uv
        )

    def get_existed_os_path(self) -> Optional[str]:
        """
        Get the path from system environment variables, implemented by subclasses
:return:
        """
        return self.ctx.python_service.get_os_uv_path()

    def on_existed_chosen(self, file_path: str) -> None:
        """
        Callback after selecting a local file, implemented by subclasses
:param file_path: Path of the local file
:return:
        """
        self.ctx.env_config.uv_path = file_path
        self.check_and_update_display()

    def after_progress_done(self, success: bool, msg: str) -> None:
        """
        Callback for installation completion, implemented by subclasses
:param success: Whether successful
:param msg: Information message
:return:
        """
        if success:
            self.ctx.env_config.uv_path = DEFAULT_UV_PATH
            self.check_and_update_display()
        else:
            self.update_display(FluentIcon.INFO.icon(color=FluentThemeColor.RED.value), gt(msg))

    def get_display_content(self) -> Tuple[QIcon, str]:
        """
        Get the status to display, implemented by subclasses
:return: Icon and text to display
        """
        uv_path = self.ctx.env_config.uv_path

        if uv_path == '':
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.RED.value)
            msg = gt(Lng.UI_K_756016AC5D)
        elif not os.path.exists(uv_path):
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.RED.value)
            msg = gt(Lng.UI_K_D9523E347C) + ' ' + uv_path
        else:
            uv_version = self.ctx.python_service.get_uv_version()
            if uv_version is None:
                icon = FluentIcon.INFO.icon(color=FluentThemeColor.RED.value)
                msg = gt(Lng.UI_K_2A8ABDB950) + ' ' + uv_path
            else:
                icon = FluentIcon.INFO.icon(color=FluentThemeColor.DEFAULT_BLUE.value)
                msg = f"{gt(Lng.UI_K_9D5BF2A10A)}" + ' ' + uv_path

        return icon, msg

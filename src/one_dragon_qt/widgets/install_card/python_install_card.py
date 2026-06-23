import os
from PySide6.QtGui import QIcon
from qfluentwidgets import FluentIcon, FluentThemeColor
from typing import Tuple

from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon.envs.env_config import DEFAULT_VENV_DIR_PATH, DEFAULT_VENV_PYTHON_PATH
from one_dragon_qt.widgets.install_card.wtih_existed_install_card import WithExistedInstallCard
from one_dragon.utils.i18_utils import gt
from one_dragon.i18n import Lng


class PythonInstallCard(WithExistedInstallCard):

    def __init__(self, ctx: OneDragonEnvContext):
        WithExistedInstallCard.__init__(
            self,
            ctx=ctx,
            title_cn=Lng.UI_K_B613B48F7B,
            install_method=ctx.python_service.uv_install_python_venv,
        )

    def on_existed_chosen(self, file_path: str) -> None:
        """
        Callback after selecting a local file, implemented by subclasses
:param file_path: Path of the local file
:return:
        """
        self.ctx.env_config.python_path = file_path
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
        else:
            self.update_display(FluentIcon.INFO.icon(color=FluentThemeColor.RED.value), gt(msg))

    def get_display_content(self) -> Tuple[QIcon, str]:
        """
        Get the status to display, implemented by subclasses
:return: Icon and text to display
        """
        python_path = self.ctx.env_config.python_path

        if python_path == '':
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.RED.value)
            msg = f"{gt(Lng.UI_K_D8638D42B5)} {DEFAULT_VENV_DIR_PATH}"
        elif not os.path.exists(python_path):
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.RED.value)
            msg = gt(Lng.UI_K_D9523E347C) + ' ' + python_path
        elif python_path != DEFAULT_VENV_PYTHON_PATH:
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.RED.value)
            msg = f"{gt(Lng.UI_K_A2DE3F052E)}: {DEFAULT_VENV_DIR_PATH}"
        else:
            python_version = self.ctx.python_service.get_python_version()
            if python_version is None:
                icon = FluentIcon.INFO.icon(color=FluentThemeColor.RED.value)
                msg = gt(Lng.UI_K_5804A0D026) + ' ' + python_path
            elif not python_version.startswith(self.ctx.project_config.python_version):
                icon = FluentIcon.INFO.icon(color=FluentThemeColor.GOLD.value)
                msg = (f"{gt(Lng.UI_K_9B601B8EFA)}: {python_version}; "
                       f"{gt(Lng.UI_K_FFAA395F6A)}: {self.ctx.project_config.python_version} "
                       + python_path)
            else:
                icon = FluentIcon.INFO.icon(color=FluentThemeColor.DEFAULT_BLUE.value)
                msg = f"{gt(Lng.UI_K_9D5BF2A10A)}" + ' ' + python_path

        return icon, msg

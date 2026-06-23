from PySide6.QtGui import QIcon
from qfluentwidgets import FluentIcon, FluentThemeColor
from typing import Tuple

from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
from one_dragon_qt.widgets.install_card.base_install_card import BaseInstallCard
from one_dragon.utils.i18_utils import gt
from one_dragon.i18n import Lng


class VenvInstallCard(BaseInstallCard):

    def __init__(self, ctx: OneDragonEnvContext):
        BaseInstallCard.__init__(
            self,
            ctx=ctx,
            title_cn=Lng.UI_K_158744A80F,
            install_method=ctx.python_service.uv_sync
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
        is_synced = self.ctx.python_service.uv_check_sync_status()
        if is_synced:
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.DEFAULT_BLUE.value)
            msg = f"{gt(Lng.UI_K_4F956DD889)}"
        else:
            icon = FluentIcon.INFO.icon(color=FluentThemeColor.RED.value)
            msg = gt(Lng.UI_K_F4C48C9627)

        return icon, msg

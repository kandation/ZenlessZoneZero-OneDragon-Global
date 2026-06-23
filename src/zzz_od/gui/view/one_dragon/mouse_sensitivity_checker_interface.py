from PySide6.QtWidgets import QWidget

from one_dragon_qt.view.app_run_interface import AppRunInterface
from one_dragon_qt.widgets.setting_card.help_card import HelpCard
from zzz_od.application.game_config_checker.mouse_sensitivity_checker import (
    mouse_sensitivity_checker_const,
)
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class MouseSensitivityCheckerInterface(AppRunInterface):

    def __init__(self,
                 ctx: ZContext,
                 parent=None):
        self.ctx: ZContext = ctx
        self.app: ZApplication | None = None

        AppRunInterface.__init__(
            self,
            ctx=ctx,
            app_id=mouse_sensitivity_checker_const.APP_ID,
            object_name='mouse_sensitivity_checker_interface',
            nav_text_cn=Lng.UI_K_8F5A0AEBA2,
            parent=parent,
        )

    def get_widget_at_top(self) -> QWidget:
        return HelpCard(
            title=gt(Lng.UI_K_9E1BB02B03),
            content=gt(Lng.UI_K_847C632577)
        )

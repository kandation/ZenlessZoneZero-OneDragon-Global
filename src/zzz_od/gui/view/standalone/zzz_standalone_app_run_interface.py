from __future__ import annotations

from PySide6.QtWidgets import QWidget
from qfluentwidgets import FluentIcon

from one_dragon_qt.view.standalone_app_run_interface import StandaloneRunInterface
from one_dragon_qt.widgets.setting_card.help_card import HelpCard
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class ZStandaloneAppRunInterface(StandaloneRunInterface):

    def __init__(self, ctx: ZContext, parent=None):
        self.ctx: ZContext = ctx
        StandaloneRunInterface.__init__(
            self,
            ctx=ctx,
            object_name='standalone_app_run_interface',
            nav_text_cn=Lng.UI_K_A6FA0F51EC,
            nav_icon=FluentIcon.APPLICATION,
            parent=parent,
        )

    def get_widget_at_top(self) -> QWidget:
        return HelpCard(
            url='https://one-dragon.com/zzz/zh/feat_standalone_app.html',
            title=gt(Lng.UI_K_643AD6F80F),
            content=gt(Lng.UI_K_96EE49B8FC),
        )

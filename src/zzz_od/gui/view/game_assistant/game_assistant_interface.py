from qfluentwidgets import FluentIcon

from one_dragon_qt.widgets.pivot_navi_interface import PivotNavigatorInterface
from zzz_od.context.zzz_context import ZContext
from zzz_od.gui.view.battle_assistant.battle_assistant_interface import (
    BattleAssistantInterface,
)
from zzz_od.gui.view.game_assistant.commission_assistant_interface import (
    CommissionAssistantRunInterface,
)
from one_dragon.i18n import Lng


class GameAssistantInterface(PivotNavigatorInterface):
    """
    Game assistant interface, inherits from PivotNavigatorInterface. Responsible for integrating various combat-related sub-interfaces.
    """

    def __init__(self, ctx: ZContext, parent=None):
        """
        Initialize the game assistant interface. :param ctx: Application context, containing configuration and state information. :param parent: Parent widget, defaults to None.
        """
        self.ctx: ZContext = ctx
        PivotNavigatorInterface.__init__(self, object_name='game_assistant_interface', parent=parent,
                                         nav_text_cn=Lng.UI_K_C3A30D933D, nav_icon=FluentIcon.GAME)

    def create_sub_interface(self):
        """
        Create and add various sub-interfaces of the game assistant, including battle assistant and commission assistant interfaces.
        """
        self.add_sub_interface(BattleAssistantInterface(self.ctx))
        self.add_sub_interface(CommissionAssistantRunInterface(self.ctx))

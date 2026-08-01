from PySide6.QtWidgets import QWidget
from qfluentwidgets import FluentIcon

from one_dragon.base.config.config_item import ConfigItem
from one_dragon_qt.services.app_setting.app_setting_provider import GroupIdMixin
from one_dragon_qt.utils.config_utils import get_prop_adapter
from one_dragon_qt.widgets.column import Column
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import (
    ComboBoxSettingCard,
)
from one_dragon_qt.widgets.setting_card.switch_setting_card import SwitchSettingCard
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from zzz_od.application.battle_assistant.auto_battle_config import (
    get_auto_battle_op_config_list,
)
from zzz_od.application.coffee import coffee_app_const
from zzz_od.application.coffee.coffee_config import (
    CoffeeCardNumEnum,
    CoffeeChallengeWay,
    CoffeeChooseWay,
    CoffeeConfig,
    CoffeeTransportPoint,
)
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class CoffeeSettingInterface(VerticalScrollInterface, GroupIdMixin):

    def __init__(self, ctx: ZContext, parent=None):
        self.ctx: ZContext = ctx

        VerticalScrollInterface.__init__(
            self,
            object_name='zzz_coffee_plan_interface',
            content_widget=None, parent=parent,
            nav_text_cn=Lng.UI_COFFEE_PLAN
        )

        self.config: CoffeeConfig | None = None

    def get_content_widget(self) -> QWidget:
        content_widget = Column()

        self.transport_point_opt = ComboBoxSettingCard(icon=FluentIcon.SEND, title=gt(Lng.UI_K_6BED3DC501), options_enum=CoffeeTransportPoint)
        content_widget.add_widget(self.transport_point_opt)

        self.choose_way_opt = ComboBoxSettingCard(icon=FluentIcon.CALENDAR, title=gt(Lng.UI_COFFEE_SELECTION), options_enum=CoffeeChooseWay)
        content_widget.add_widget(self.choose_way_opt)

        self.challenge_way_opt = ComboBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_CHALLENGE_AFTER_DRINKING), options_enum=CoffeeChallengeWay)
        content_widget.add_widget(self.challenge_way_opt)

        self.card_num_opt = ComboBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_AMOUNT_OUTSIDE_ENERGY_PLAN), options_enum=CoffeeCardNumEnum)
        content_widget.add_widget(self.card_num_opt)

        self.predefined_team_opt = ComboBoxSettingCard(icon=FluentIcon.PEOPLE, title=gt(Lng.UI_PREDEFINED_TEAM))
        self.predefined_team_opt.value_changed.connect(self.on_predefined_team_changed)
        content_widget.add_widget(self.predefined_team_opt)

        self.auto_battle_opt = ComboBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_AUTO_BATTLE))
        content_widget.add_widget(self.auto_battle_opt)

        self.run_charge_plan_afterwards_opt = SwitchSettingCard(
            icon=FluentIcon.CALENDAR, title=gt(Lng.OP_RUN_ENERGY_PLAN_AFTER_COMPLETION), content=gt(Lng.UI_K_F53A544AF4)
        )
        content_widget.add_widget(self.run_charge_plan_afterwards_opt)

        content_widget.add_stretch(1)

        return content_widget

    def on_interface_shown(self) -> None:
        VerticalScrollInterface.on_interface_shown(self)

        self.config = self.ctx.run_context.get_config(
            app_id=coffee_app_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=self.group_id,
        )

        self.transport_point_opt.init_with_adapter(get_prop_adapter(self.config, 'transport_point'))
        self.choose_way_opt.init_with_adapter(get_prop_adapter(self.config, 'choose_way'))
        self.challenge_way_opt.init_with_adapter(get_prop_adapter(self.config, 'challenge_way'))
        self.card_num_opt.init_with_adapter(get_prop_adapter(self.config, 'card_num'))

        config_list = ([ConfigItem(Lng.UI_K_200793F9FE, -1)] +
                       [ConfigItem(team.name, team.idx) for team in self.ctx.team_config.team_list])
        self.predefined_team_opt.set_options_by_list(config_list)
        self.predefined_team_opt.init_with_adapter(get_prop_adapter(self.config, 'predefined_team_idx'))

        self.auto_battle_opt.set_options_by_list(get_auto_battle_op_config_list('auto_battle'))
        self.auto_battle_opt.init_with_adapter(get_prop_adapter(self.config, 'auto_battle'))
        team_idx = self.predefined_team_opt.combo_box.currentData()
        self.auto_battle_opt.setVisible(team_idx == -1)

        self.run_charge_plan_afterwards_opt.init_with_adapter(get_prop_adapter(self.config, 'run_charge_plan_afterwards'))

    def on_predefined_team_changed(self, idx: int, value: str) -> None:
        team_idx = self.predefined_team_opt.combo_box.currentData()
        self.auto_battle_opt.setVisible(team_idx == -1)

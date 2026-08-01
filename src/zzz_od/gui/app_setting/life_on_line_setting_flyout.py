from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout

from one_dragon.base.config.config_item import ConfigItem
from one_dragon_qt.utils.config_utils import get_prop_adapter
from one_dragon_qt.widgets.app_setting.app_setting_flyout import AppSettingFlyout
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import (
    ComboBoxSettingCard,
)
from one_dragon_qt.widgets.setting_card.setting_card_base import SettingCardBase
from one_dragon_qt.widgets.setting_card.spin_box_setting_card import SpinBoxSettingCard
from zzz_od.application.life_on_line import life_on_line_const
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class LifeOnLineSettingFlyout(AppSettingFlyout):
    """Life on line configuration popup"""

    def _setup_ui(self, layout: QVBoxLayout) -> None:
        self.times_opt = SpinBoxSettingCard(
            icon='', title=gt(Lng.UI_K_EB8204C65D),
            minimum=0, maximum=20000,
            margins=self.card_margins,
        )
        layout.addWidget(self.times_opt)

        self.done_title = SettingCardBase(icon='', title=gt(Lng.UI_K_667FA5F2CA), margins=self.card_margins)
        self.done_value = SettingCardBase(icon='', title='', margins=self.card_margins)

        done_row = QHBoxLayout()
        done_row.setSpacing(8)
        done_row.addWidget(self.done_title)
        done_row.addWidget(self.done_value)
        layout.addLayout(done_row)

        self.team_opt = ComboBoxSettingCard(
            icon='', title=gt(Lng.UI_PREDEFINED_TEAM),
            margins=self.card_margins,
        )
        layout.addWidget(self.team_opt)

    def init_config(self) -> None:
        config = self.ctx.run_context.get_config(
            app_id=life_on_line_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=self.group_id,
        )
        run_record = self.ctx.run_context.get_run_record(
            instance_idx=self.ctx.current_instance_idx,
            app_id=life_on_line_const.APP_ID,
        )

        self.times_opt.init_with_adapter(get_prop_adapter(config, 'daily_plan_times'))
        self.done_value.titleLabel.setText(f'当日: {run_record.daily_run_times}')

        team_list = ([ConfigItem(Lng.UI_K_200793F9FE, -1)] +
                     [ConfigItem(team.name, team.idx) for team in self.ctx.team_config.team_list])
        self.team_opt.set_options_by_list(team_list)
        self.team_opt.init_with_adapter(get_prop_adapter(config, 'predefined_team_idx'))

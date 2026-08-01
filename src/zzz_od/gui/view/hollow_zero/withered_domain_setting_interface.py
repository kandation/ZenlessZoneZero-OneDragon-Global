from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import FluentIcon, PushSettingCard

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon_qt.services.app_setting.app_setting_provider import GroupIdMixin
from one_dragon_qt.utils.config_utils import get_prop_adapter
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import (
    ComboBoxSettingCard,
)
from one_dragon_qt.widgets.setting_card.help_card import HelpCard
from one_dragon_qt.widgets.setting_card.spin_box_setting_card import SpinBoxSettingCard
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from zzz_od.application.hollow_zero.withered_domain import withered_domain_const
from zzz_od.application.hollow_zero.withered_domain.withered_domain_config import (
    HollowZeroExtraExitEnum,
    HollowZeroExtraTask,
)
from zzz_od.hollow_zero.hollow_zero_challenge_config import (
    HollowZeroChallengeConfig,
    get_all_hollow_zero_challenge_config,
)
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt

if TYPE_CHECKING:
    from zzz_od.context.zzz_context import ZContext


class WitheredDomainSettingInterface(VerticalScrollInterface, GroupIdMixin):

    def __init__(self, ctx: ZContext):
        super().__init__(
            content_widget=None,
            object_name="withered_domain_setting_interface",
            nav_text_cn=Lng.UI_K_BC996E77A2,
        )

        self.ctx: ZContext = ctx

    def get_content_widget(self) -> QWidget:
        # widget
        col_widget = QWidget(self)
        col_layout = QHBoxLayout(col_widget)
        col_layout.setContentsMargins(0, 0, 0, 0)
        col_widget.setLayout(col_layout)

        # widget ，
        col_layout.addWidget(self._get_left_opts(), stretch=1)
        col_layout.addWidget(self._get_right_opts(), stretch=1)

        return col_widget

    def _get_left_opts(self) -> QWidget:
        # See code.
        left_widget = QWidget(self)
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_widget.setLayout(left_layout)

        self.help_opt = HelpCard(url='https://one-dragon.com/zzz/zh/feat/feat_one_dragon/hollow_zero.html')
        left_layout.addWidget(self.help_opt)

        # ，“”
        self.mission_opt = ComboBoxSettingCard(
            icon=FluentIcon.GAME,  # See code.
            title=gt(Lng.UI_CHALLENGE_DUNGEON),
            content=gt(Lng.UI_K_CCB5A53186),
        )
        left_layout.addWidget(self.mission_opt)

        # See code.
        self.weekly_plan_times_opt = SpinBoxSettingCard(
            icon=FluentIcon.CALENDAR,  # See code.
            title=gt(Lng.UI_K_CD91D89667),
            content=gt(Lng.UI_K_B9324A67AA)
        )
        left_layout.addWidget(self.weekly_plan_times_opt)

        self.extra_task_opt = ComboBoxSettingCard(
            icon=FluentIcon.CALENDAR,  # See code.
            title=gt(Lng.UI_K_8C9985E5C3),
            content=gt(Lng.UI_K_5518E526DA),
            options_enum=HollowZeroExtraTask
        )
        left_layout.addWidget(self.extra_task_opt)

        left_layout.addStretch(1)
        return left_widget

    def _get_right_opts(self) -> QWidget:
        # See code.
        right_widget = QWidget(self)
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_widget.setLayout(right_layout)

        self.run_record_opt = PushSettingCard(
            icon=FluentIcon.SYNC,
            title=gt(Lng.UI_RUN_RECORDS),
            text=gt('Reset record')
        )
        self.run_record_opt.clicked.connect(self._on_reset_record_clicked)
        right_layout.addWidget(self.run_record_opt)

        # ，“”
        self.challenge_config_opt = ComboBoxSettingCard(
            icon=FluentIcon.SETTING,  # See code.
            title=gt(Lng.UI_CHALLENGE_CONFIG), content=gt(Lng.UI_K_263ED11D89),
        )
        right_layout.addWidget(self.challenge_config_opt)

        self.daily_plan_times_opt = SpinBoxSettingCard(
            icon=FluentIcon.CALENDAR,  # See code.
            title=gt(Lng.UI_DAILY_ENTRY_COUNT),
            content=gt(Lng.UI_K_FB3440850A),
        )
        right_layout.addWidget(self.daily_plan_times_opt)

        self.extra_exit_opt = ComboBoxSettingCard(
            icon=FluentIcon.CALENDAR,  # See code.
            title=gt(Lng.UI_K_93A53EAB4D),
            content=gt(Lng.UI_K_9C094318BB),
            options_enum=HollowZeroExtraExitEnum
        )
        right_layout.addWidget(self.extra_exit_opt)

        right_layout.addStretch(1)
        return right_widget

    def on_interface_shown(self) -> None:
        """
        Initialize when sub-interface is shown
        :return:
        """
        super().on_interface_shown()

        self.config = self.ctx.run_context.get_config(
            app_id=withered_domain_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=self.group_id,
        )
        self.run_record = self.ctx.run_context.get_run_record(
            instance_idx=self.ctx.current_instance_idx,
            app_id=withered_domain_const.APP_ID,
        )

        self._update_mission_options()
        self.mission_opt.init_with_adapter(get_prop_adapter(self.config, 'mission_name'))

        self._update_challenge_config_options()
        self.challenge_config_opt.init_with_adapter(self.config.challenge_config_adapter)

        self._update_run_record_display()

        self.weekly_plan_times_opt.init_with_adapter(get_prop_adapter(self.config, 'weekly_plan_times'))
        self.daily_plan_times_opt.init_with_adapter(get_prop_adapter(self.config, 'daily_plan_times'))
        self.extra_task_opt.init_with_adapter(get_prop_adapter(self.config, 'extra_task'))
        self.extra_exit_opt.init_with_adapter(get_prop_adapter(self.config, 'extra_exit'))

    def _update_run_record_display(self) -> None:
        if self.run_record.period_reward_complete:
            content = Lng.UI_K_6789BC29C9
        elif self.run_record.no_eval_point:
            content = Lng.UI_K_4F1BD76ECF
        else:
            content = f'通关次数 本日: {self.run_record.daily_run_times}, 本周: {self.run_record.weekly_run_times}'
        self.run_record_opt.setContent(content)

    def _update_mission_options(self) -> None:
        self.mission_opt.blockSignals(True)
        mission_list: list[str] = self.ctx.compendium_service.get_hollow_zero_mission_name_list()
        opt_list = [
            ConfigItem(mission_name)
            for mission_name in mission_list
        ]
        self.mission_opt.set_options_by_list(opt_list)
        self.mission_opt.blockSignals(False)

    def _update_challenge_config_options(self) -> None:
        """
        yml
        :return:
        """
        config_list: list[HollowZeroChallengeConfig] = get_all_hollow_zero_challenge_config()
        opt_list = [
            ConfigItem(config.module_name, config.module_name)
            for config in config_list
        ]
        self.challenge_config_opt.set_options_by_list(opt_list)

    def _on_reset_record_clicked(self) -> None:
        self.run_record.reset_for_weekly()
        log.info(*log_nt('Reset succeeded'))
        self._update_run_record_display()

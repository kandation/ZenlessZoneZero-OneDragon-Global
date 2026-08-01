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
from zzz_od.application.battle_assistant.auto_battle_config import (
    get_auto_battle_op_config_list,
)
from zzz_od.application.world_patrol import world_patrol_const
from zzz_od.application.world_patrol.world_patrol_config import WorldPatrolConfig
from zzz_od.application.world_patrol.world_patrol_run_record import WorldPatrolRunRecord
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt

if TYPE_CHECKING:
    from zzz_od.context.zzz_context import ZContext


class WorldPatrolSettingInterface(VerticalScrollInterface, GroupIdMixin):

    def __init__(self, ctx: ZContext):
        super().__init__(
            content_widget=None,
            object_name="world_patrol_setting_interface",
            nav_text_cn=Lng.UI_K_D1CD82CD80,
        )

        self.ctx: ZContext = ctx
        self.config: WorldPatrolConfig | None = None
        self.run_record: WorldPatrolRunRecord | None = None

    def get_content_widget(self) -> QWidget:
        widget = QWidget(self)
        col_layout = QHBoxLayout(widget)
        col_layout.setContentsMargins(0, 0, 0, 0)
        widget.setLayout(col_layout)

        # widget ，
        col_layout.addWidget(self._get_left_opts(), stretch=1)
        col_layout.addWidget(self._get_right_opts(), stretch=1)

        return widget

    def _get_left_opts(self) -> QWidget:
        # See code.
        widget = QWidget(self)
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        widget.setLayout(layout)

        self.help_opt = HelpCard(url='https://one-dragon.com/zzz/zh/feat/feat_one_dragon/world_patrol.html')
        layout.addWidget(self.help_opt)

        self.auto_battle_opt = ComboBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_AUTO_BATTLE))
        layout.addWidget(self.auto_battle_opt)

        self.ui_disappear_seconds_opt = SpinBoxSettingCard(
            icon=FluentIcon.STOP_WATCH,
            title=gt(Lng.UI_K_BF3C8A0150),
            content=gt(Lng.UI_K_B0F94D05BF),
            maximum=999,
        )
        layout.addWidget(self.ui_disappear_seconds_opt)

        self.route_retry_times_opt = SpinBoxSettingCard(
            icon=FluentIcon.SYNC,
            title=gt(Lng.UI_K_B2A549C8FE),
            content=gt(Lng.UI_K_7E32182437),
        )
        layout.addWidget(self.route_retry_times_opt)

        self.daily_loop_count_opt = SpinBoxSettingCard(
            icon=FluentIcon.CALENDAR,
            title=gt(Lng.UI_K_6B1606D277),
            content=gt(Lng.UI_K_D19CFFDAA2),
        )
        layout.addWidget(self.daily_loop_count_opt)

        layout.addStretch(1)
        return widget

    def _get_right_opts(self) -> QWidget:
        # See code.
        widget = QWidget(self)
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        widget.setLayout(layout)

        self.run_record_opt = PushSettingCard(
            icon=FluentIcon.HISTORY,
            title=gt(Lng.UI_RUN_RECORDS),
            text=gt('Reset record')
        )
        self.run_record_opt.setFixedHeight(50)
        self.run_record_opt.clicked.connect(self._on_reset_record_clicked)
        layout.addWidget(self.run_record_opt)

        self.route_list_opt = ComboBoxSettingCard(icon=FluentIcon.MENU, title=gt(Lng.UI_K_349E43521F))
        layout.addWidget(self.route_list_opt)

        self.ui_disappear_action_opt = ComboBoxSettingCard(
            icon=FluentIcon.POWER_BUTTON,
            title=gt(Lng.UI_K_66A17F4B2D),
            content=gt(Lng.UI_K_A028F61B7C),
        )
        layout.addWidget(self.ui_disappear_action_opt)

        self.route_retry_action_opt = ComboBoxSettingCard(
            icon=FluentIcon.ROTATE,
            title=gt(Lng.UI_K_F230A7D812),
            content=gt(Lng.UI_K_0579E0D315),
        )
        layout.addWidget(self.route_retry_action_opt)

        self.loop_interval_seconds_opt = SpinBoxSettingCard(
            icon=FluentIcon.QUIET_HOURS,
            title=gt(Lng.UI_K_C49E6D962F),
            content=gt(Lng.UI_K_6B591CDD29),
            minimum=0,
            maximum=86400,
        )
        layout.addWidget(self.loop_interval_seconds_opt)

        layout.addStretch(1)
        return widget

    def on_interface_shown(self) -> None:
        super().on_interface_shown()

        self.config = self.ctx.run_context.get_config(
            app_id=world_patrol_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=self.group_id,
        )
        self.run_record = self.ctx.run_context.get_run_record(
            app_id=world_patrol_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
        )

        config_list = [
            ConfigItem(i.name)
            for i in self.ctx.world_patrol_service.get_world_patrol_route_lists()
        ]
        self.route_list_opt.set_options_by_list(
            [ConfigItem(Lng.UI_K_A8B0C20416, value='')]
            +
            config_list
        )
        self.route_list_opt.init_with_adapter(get_prop_adapter(self.config, 'route_list'))

        self.auto_battle_opt.set_options_by_list(get_auto_battle_op_config_list('auto_battle'))
        self.auto_battle_opt.init_with_adapter(get_prop_adapter(self.config, 'auto_battle'))

        self.ui_disappear_action_opt.set_options_by_list(
            [
                ConfigItem(Lng.UI_K_116B2EC968, WorldPatrolConfig.UI_DISAPPEAR_SILENT_FAIL),
                ConfigItem(Lng.UI_K_82CC843BFF, WorldPatrolConfig.UI_DISAPPEAR_RESTART_SKIP),
                ConfigItem(Lng.UI_K_71A49A2352, WorldPatrolConfig.UI_DISAPPEAR_RESTART_RETRY),
            ]
        )
        self.ui_disappear_action_opt.init_with_adapter(get_prop_adapter(self.config, 'ui_disappear_action'))
        self.ui_disappear_seconds_opt.init_with_adapter(get_prop_adapter(self.config, 'ui_disappear_seconds'))

        self.route_retry_times_opt.init_with_adapter(get_prop_adapter(self.config, 'route_retry_times'))

        self.route_retry_action_opt.set_options_by_list(
            [
                ConfigItem(Lng.UI_K_3996AB72E3, WorldPatrolConfig.ROUTE_RETRY_ACTION_SKIP),
                ConfigItem(Lng.UI_K_2B3ABF4408, WorldPatrolConfig.ROUTE_RETRY_ACTION_RETRY),
            ]
        )
        self.route_retry_action_opt.init_with_adapter(get_prop_adapter(self.config, 'route_retry_action'))

        self.daily_loop_count_opt.init_with_adapter(get_prop_adapter(self.config, 'daily_loop_count'))
        self.loop_interval_seconds_opt.init_with_adapter(get_prop_adapter(self.config, 'loop_interval_seconds'))

        self._update_run_record_display()

    def _update_run_record_display(self) -> None:
        """Refresh the subtitle of the 'Run Record' card to display the day's progress."""
        if self.run_record is None:
            return
        total = self.config.daily_loop_count if self.config is not None else 1
        # +
        per_round = self.run_record.routes_per_round
        # finished  completed_rounds，
        partial = (len(self.run_record.finished) % per_round) / per_round if per_round > 0 else 0.0
        progress = min(self.run_record.completed_rounds + partial, total)
        content = f'当日进度 {progress:.2f}/{total}'
        self.run_record_opt.setContent(content)

    def _on_reset_record_clicked(self) -> None:
        if self.run_record is None:
            log.warning(*log_nt('Run record not initialized'))
            return
        self.run_record.reset_record()
        log.info(*log_nt('Records reset'))
        self._update_run_record_display()

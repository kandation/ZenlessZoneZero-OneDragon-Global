from PySide6.QtWidgets import QWidget
from qfluentwidgets import (
    BodyLabel,
    FluentIcon,
    FluentThemeColor,
    MessageBox,
    PlainTextEdit,
    PushButton,
    SubtitleLabel,
    ToolButton,
)

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.widgets.column import Column
from one_dragon_qt.widgets.combo_box import ComboBox
from one_dragon_qt.widgets.row import Row
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import (
    ComboBoxSettingCard,
)
from one_dragon_qt.widgets.setting_card.switch_setting_card import SwitchSettingCard
from one_dragon_qt.widgets.setting_card.text_setting_card import TextSettingCard
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from zzz_od.application.battle_assistant.auto_battle_config import (
    get_auto_battle_op_config_list,
)
from zzz_od.application.hollow_zero.lost_void.lost_void_challenge_config import (
    LostVoidChallengeConfig,
    LostVoidPeriodBuffNo,
    get_all_lost_void_challenge_config,
    get_lost_void_challenge_new_name,
)
from zzz_od.config.team_config import PredefinedTeamInfo
from zzz_od.context.zzz_context import ZContext
from zzz_od.gui.view.one_dragon.predefined_team_interface import TeamSettingCard
from one_dragon.i18n import Lng


class LostVoidChallengeConfigInterface(VerticalScrollInterface):

    def __init__(self, ctx: ZContext, parent=None):
        VerticalScrollInterface.__init__(
            self,
            object_name='lost_void_challenge_config_interface',
            parent=parent,
            content_widget=None,
            nav_text_cn=Lng.UI_K_0E51AF8800
        )

        self.ctx: ZContext = ctx
        self.chosen_config: LostVoidChallengeConfig | None = None

    def get_content_widget(self) -> QWidget:
        content_widget = Row()

        content_widget.add_widget(self._init_left_part(), stretch=1)
        content_widget.add_widget(self._init_right_part(), stretch=1)

        return content_widget

    def _init_left_part(self) -> QWidget:
        widget = Column()

        btn_row = Row()
        widget.add_widget(btn_row)

        self.existed_yml_btn = ComboBox()
        self.existed_yml_btn.setPlaceholderText(gt(Lng.UI_K_02ED03D509))
        self.existed_yml_btn.currentIndexChanged.connect(self._on_choose_existed_yml)
        btn_row.add_widget(self.existed_yml_btn)

        self.create_btn = PushButton(text=gt(Lng.UI_K_26BB841878))
        self.create_btn.clicked.connect(self._on_create_clicked)
        btn_row.add_widget(self.create_btn)

        self.copy_btn = PushButton(text=gt(Lng.UI_K_79D3ABE929))
        self.copy_btn.clicked.connect(self._on_copy_clicked)
        btn_row.add_widget(self.copy_btn)

        self.delete_btn = ToolButton(FluentIcon.DELETE)
        self.delete_btn.clicked.connect(self._on_delete_clicked)
        btn_row.add_widget(self.delete_btn)

        self.cancel_btn = PushButton(text=gt(Lng.UI_K_B15D91274E))
        self.cancel_btn.clicked.connect(self._on_cancel_clicked)
        btn_row.add_widget(self.cancel_btn)

        btn_row.add_stretch(1)

        self.error_message = BodyLabel(text='')
        self.error_message.setTextColor(FluentThemeColor.RED.value)
        widget.add_widget(self.error_message)

        self.name_opt = TextSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_CONFIGURATION_NAME), content=gt(Lng.UI_K_B431FB8C3B))
        self.name_opt.value_changed.connect(self._on_name_changed)
        widget.add_widget(self.name_opt)

        self.predefined_team_opt = ComboBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_PREDEFINED_TEAM))
        widget.add_widget(self.predefined_team_opt)

        self.priority_team_opt = SwitchSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_F11F71187A),
                                                   content=gt(Lng.UI_K_070F313F5C))
        self.priority_team_opt.value_changed.connect(self.on_priority_team_changed)
        widget.add_widget(self.priority_team_opt)

        self.manually_choose_agent_opt = SwitchSettingCard(icon=FluentIcon.PEOPLE, title=gt(Lng.UI_K_CB3E43E3D0),
                                                           content=gt(Lng.UI_AGENT_CONFIG_REQUIRED))
        self.manually_choose_agent_opt.value_changed.connect(self.on_manually_choose_agent_changed)
        widget.add_widget(self.manually_choose_agent_opt)

        self.team_info_card = TeamSettingCard(only_agents=True)
        self.team_info_card.changed.connect(self._on_team_info_changed)
        widget.add_widget(self.team_info_card)

        self.auto_battle_opt = ComboBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_AUTO_BATTLE),
                                                   content=gt(Lng.UI_K_41C3D72B39))
        self.auto_battle_opt.value_changed.connect(self._on_auto_battle_config_changed)
        widget.add_widget(self.auto_battle_opt)

        self.chase_new_mode_opt = SwitchSettingCard(icon=FluentIcon.TAG, title=gt(Lng.UI_K_BD8000E2E2),
                                                      content=gt(Lng.UI_PRIORIZE_UNMAXED_STRATEGY))
        self.chase_new_mode_opt.value_changed.connect(self._on_chase_new_mode_toggled)
        widget.add_widget(self.chase_new_mode_opt)

        self.investigation_strategy_opt = ComboBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_C358A71C97),
                                                              options_enum=LostVoidPeriodBuffNo)
        widget.add_widget(self.investigation_strategy_opt)

        self.period_buff_no_opt = ComboBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_E1DC091971),
                                                      options_enum=LostVoidPeriodBuffNo)
        widget.add_widget(self.period_buff_no_opt)

        self.store_gold_opt = SwitchSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_9BC58F2A7B),
                                                content=gt(Lng.UI_DISABLE_FOR_FAST_FARM))
        widget.add_widget(self.store_gold_opt)

        self.store_blood_opt = SwitchSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_6C5AACBB1B),
                                                 content=gt(Lng.UI_K_C2AAFFD89F))
        widget.add_widget(self.store_blood_opt)

        self.store_blood_min_opt = TextSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_6C5AACBB1B),
                                                   content=gt(Lng.UI_K_F339CB39E6))
        widget.add_widget(self.store_blood_min_opt)

        self.priority_new_opt = SwitchSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_2F2814DF6F),
                                                  content=gt(Lng.UI_K_2539F710BF))
        widget.add_widget(self.priority_new_opt)

        self.buy_only_priority_1_opt = TextSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_F7151C2789),
                                                       content=gt(Lng.UI_K_406C6C02A0))
        widget.add_widget(self.buy_only_priority_1_opt)

        self.buy_only_priority_2_opt = TextSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_4F1E569317),
                                                       content=gt(Lng.UI_K_A90100AE79))
        widget.add_widget(self.buy_only_priority_2_opt)

        widget.add_stretch(1)
        return widget

    def _init_right_part(self) -> QWidget:
        widget = Column()

        artifact_priority_widget = Column()
        widget.add_widget(artifact_priority_widget)
        artifact_priority_title = SubtitleLabel(text=gt(Lng.UI_K_DF9992B4B0))
        artifact_priority_widget.v_layout.addWidget(artifact_priority_title)
        self.artifact_priority_input = PlainTextEdit()
        self.artifact_priority_input.textChanged.connect(self._on_artifact_priority_changed)
        artifact_priority_widget.v_layout.addWidget(self.artifact_priority_input)

        artifact_priority_widget_2 = Column()
        widget.add_widget(artifact_priority_widget_2)
        artifact_priority_title_2 = SubtitleLabel(text=gt(Lng.UI_K_B230156425))
        artifact_priority_widget.v_layout.addWidget(artifact_priority_title_2)
        self.artifact_priority_input_2 = PlainTextEdit()
        self.artifact_priority_input_2.textChanged.connect(self._on_artifact_priority_2_changed)
        artifact_priority_widget.v_layout.addWidget(self.artifact_priority_input_2)

        region_priority_widget = Column()
        widget.add_widget(region_priority_widget)
        region_priority_title = SubtitleLabel(text=gt(Lng.UI_K_5F4D71F977))
        region_priority_widget.v_layout.addWidget(region_priority_title)
        self.region_type_priority_input = PlainTextEdit()
        self.region_type_priority_input.textChanged.connect(self._on_region_type_priority_changed)
        region_priority_widget.v_layout.addWidget(self.region_type_priority_input)

        widget.add_stretch(1)

        return widget

    def on_interface_shown(self) -> None:
        """
        Initialize when sub-interface is shown
        :return:
        """
        VerticalScrollInterface.on_interface_shown(self)
        self.ctx.lost_void.load_artifact_data()
        self.ctx.lost_void.load_investigation_strategy()
        self._update_whole_display()

    def _update_whole_display(self) -> None:
        """
        Update the overall display based on the screen image.
        :return:
        """
        chosen = self.chosen_config is not None
        is_sample = self.chosen_config is None or self.chosen_config.is_sample

        self._update_existed_yml_options()
        team_config_list = (
            [ConfigItem(Lng.UI_K_200793F9FE, -1)] +
            [ConfigItem(team.name, team.idx) for team in self.ctx.team_config.team_list]
        )
        self.predefined_team_opt.set_options_by_list(team_config_list)
        self.auto_battle_opt.set_options_by_list(get_auto_battle_op_config_list('auto_battle'))
        self.investigation_strategy_opt.set_options_by_list([
            ConfigItem(i.strategy_name)
            for i in self.ctx.lost_void.investigation_strategy_list
        ])

        if chosen:
            self.name_opt.setValue(self.chosen_config.module_name)
            self.predefined_team_opt.init_with_adapter(self.chosen_config.get_prop_adapter('predefined_team_idx'))
            self.priority_team_opt.init_with_adapter(self.chosen_config.get_prop_adapter('choose_team_by_priority'))
            self.manually_choose_agent_opt.init_with_adapter(
                self.chosen_config.get_prop_adapter('manually_choose_agent'))
            self.team_info_card.init_setting_card([], PredefinedTeamInfo(-1, '', '', self.chosen_config.team_info))
            self.auto_battle_opt.setValue(self.chosen_config.auto_battle)
            self.chase_new_mode_opt.init_with_adapter(self.chosen_config.get_prop_adapter('chase_new_mode'))
            self.investigation_strategy_opt.init_with_adapter(
                self.chosen_config.get_prop_adapter('investigation_strategy'))
            self.period_buff_no_opt.init_with_adapter(self.chosen_config.get_prop_adapter('period_buff_no'))
            self.store_gold_opt.init_with_adapter(self.chosen_config.get_prop_adapter('store_gold'))
            self.store_blood_opt.init_with_adapter(self.chosen_config.get_prop_adapter('store_blood'))
            self.store_blood_min_opt.init_with_adapter(
                self.chosen_config.get_prop_adapter('store_blood_min', getter_convert='str', setter_convert='int'))
            self.priority_new_opt.init_with_adapter(self.chosen_config.get_prop_adapter('artifact_priority_new'))
            self.buy_only_priority_1_opt.init_with_adapter(
                self.chosen_config.get_prop_adapter('buy_only_priority_1', getter_convert='str', setter_convert='int'))
            self.buy_only_priority_2_opt.init_with_adapter(
                self.chosen_config.get_prop_adapter('buy_only_priority_2', getter_convert='str', setter_convert='int'))

            self.artifact_priority_input.blockSignals(True)
            self.artifact_priority_input.setPlainText(self.chosen_config.artifact_priority_str)
            self.artifact_priority_input.blockSignals(False)

            self.artifact_priority_input_2.blockSignals(True)
            self.artifact_priority_input_2.setPlainText(self.chosen_config.artifact_priority_2_str)
            self.artifact_priority_input_2.blockSignals(False)

            self.region_type_priority_input.blockSignals(True)
            self.region_type_priority_input.setPlainText(self.chosen_config.region_type_priority_str)
            self.region_type_priority_input.blockSignals(False)

            # See code.
            self._on_chase_new_mode_toggled(self.chase_new_mode_opt.btn.isChecked())

        # See code.
        self.existed_yml_btn.setDisabled(chosen)
        self.create_btn.setDisabled(chosen)
        self.copy_btn.setDisabled(not chosen)
        self.delete_btn.setDisabled(not chosen or is_sample)
        self.cancel_btn.setDisabled(not chosen)

        self.name_opt.setDisabled(not chosen or is_sample)
        self.predefined_team_opt.setDisabled(not chosen or is_sample
                                             or self.chosen_config.choose_team_by_priority
                                             or self.chosen_config.manually_choose_agent)
        self.priority_team_opt.setDisabled(not chosen or is_sample or self.chosen_config.manually_choose_agent)
        self.manually_choose_agent_opt.setDisabled(not chosen or is_sample or self.chosen_config.choose_team_by_priority)
        self.team_info_card.setDisabled(not chosen or is_sample or not self.chosen_config.manually_choose_agent)
        self.auto_battle_opt.setDisabled(not chosen or is_sample)
        self.chase_new_mode_opt.setDisabled(not chosen or is_sample)
        self.investigation_strategy_opt.setDisabled(not chosen or is_sample or self.chosen_config.chase_new_mode)
        self.period_buff_no_opt.setDisabled(not chosen or is_sample)
        self.store_gold_opt.setDisabled(not chosen or is_sample)
        self.store_blood_opt.setDisabled(not chosen or is_sample)
        self.store_blood_min_opt.setDisabled(not chosen or is_sample)
        self.priority_new_opt.setDisabled(not chosen or is_sample)
        self.buy_only_priority_1_opt.setDisabled(not chosen or is_sample)
        self.buy_only_priority_2_opt.setDisabled(not chosen or is_sample)
        self.artifact_priority_input.setDisabled(not chosen or is_sample)
        self.artifact_priority_input_2.setDisabled(not chosen or is_sample)
        self.region_type_priority_input.setDisabled(not chosen or is_sample)

        if is_sample:
            self._update_error_message('当前为默认配置，点击复制后可修改')
        else:
            self._update_error_message('')

    def _update_existed_yml_options(self) -> None:
        """
        yml
        :return:
        """
        self.existed_yml_btn.blockSignals(True)
        self.existed_yml_btn.clear()
        config_list: list[LostVoidChallengeConfig] = get_all_lost_void_challenge_config()
        for config in config_list:
            self.existed_yml_btn.addItem(text=config.module_name, icon=None, userData=config)
        self.existed_yml_btn.setCurrentIndex(-1)
        self.existed_yml_btn.setPlaceholderText(gt(Lng.UI_K_02ED03D509))
        self.existed_yml_btn.blockSignals(False)

    def _on_choose_existed_yml(self, idx: int):
        """
        yml
        :param idx:
        :return:
        """
        self.chosen_config: LostVoidChallengeConfig = self.existed_yml_btn.items[idx].userData
        self._update_whole_display()

    def _on_create_clicked(self):
        """
        Create a new one
        :return:
        """
        if self.chosen_config is not None:
            return

        self.chosen_config = LostVoidChallengeConfig(get_lost_void_challenge_new_name(), False)
        self.chosen_config.remove_sample()

        self._update_whole_display()

    def _on_copy_clicked(self):
        """
        Copy one
        :return:
        """
        if self.chosen_config is None:
            return

        self.chosen_config.copy_new()
        self._update_whole_display()

    def _on_save_clicked(self) -> None:
        """
        Save configuration
        :return:
        """
        if self.chosen_config is None:
            return

        self.chosen_config.save()
        self._update_existed_yml_options()

    def _on_delete_clicked(self) -> None:
        """
        Delete
        :return:
        """
        _title = '删除确认'
        _content = Lng.UI_K_C0D598A8ED
        _mb = MessageBox(gt(_title), gt(_content), self)
        _mb.yesButton.setText(gt(Lng.UI_OK))
        _mb.cancelButton.setText(gt(Lng.UI_CANCEL))

        if not _mb.exec():
            return
        if self.chosen_config is None:
            return
        self.chosen_config.delete()
        self.chosen_config = None
        self._update_whole_display()

    def _on_cancel_clicked(self) -> None:
        """
        Cancel editing
        :return:
        """
        if self.chosen_config is None:
            return
        self.chosen_config = None
        self.existed_yml_btn.setCurrentIndex(-1)
        self._update_whole_display()

    def _on_name_changed(self, value: str) -> None:
        if self.chosen_config is None:
            return

        self.chosen_config.update_module_name(value)

    def _on_buy_only_priority_changed(self, value: bool):
        if self.chosen_config is None:
            return
        self.chosen_config.buy_only_priority = value

    def _on_auto_battle_config_changed(self, index, value) -> None:
        if self.chosen_config is None:
            return

        self.chosen_config.auto_battle = value

    def _update_error_message(self, msg: str) -> None:
        if msg is None or len(msg) == 0:
            self.error_message.setVisible(False)
        else:
            self.error_message.setText(msg)
            self.error_message.setVisible(True)

    def _on_artifact_priority_changed(self) -> None:
        if self.chosen_config is None:
            return

        value = self.artifact_priority_input.toPlainText()
        entry_list, err_msg = self.ctx.lost_void.check_artifact_priority_input(value)
        self._update_error_message(err_msg)

        self.chosen_config.artifact_priority = entry_list

    def _on_artifact_priority_2_changed(self) -> None:
        if self.chosen_config is None:
            return

        value = self.artifact_priority_input_2.toPlainText()
        entry_list, err_msg = self.ctx.lost_void.check_artifact_priority_input(value)
        self._update_error_message(err_msg)

        self.chosen_config.artifact_priority_2 = entry_list

    def _on_region_type_priority_changed(self) -> None:
        if self.chosen_config is None:
            return

        value = self.region_type_priority_input.toPlainText()
        entry_list, err_msg = self.ctx.lost_void.check_region_type_priority_input(value)
        self._update_error_message(err_msg)

        self.chosen_config.region_type_priority = entry_list

    def _on_chase_new_mode_toggled(self, checked: bool) -> None:
        """
        Chase new mode toggle
        """
        if self.chosen_config is None:
            return

        is_sample = self.chosen_config.is_sample
        self.investigation_strategy_opt.setDisabled(is_sample or checked)

    def on_priority_team_changed(self, value: bool) -> None:
        self.predefined_team_opt.setDisabled(
            self.chosen_config.choose_team_by_priority or self.chosen_config.choose_team_by_priority)
        self.manually_choose_agent_opt.setDisabled(value)

    def on_manually_choose_agent_changed(self, value: bool) -> None:
        self.predefined_team_opt.setDisabled(
            self.chosen_config.choose_team_by_priority or self.chosen_config.choose_team_by_priority)
        self.predefined_team_opt.setDisabled(value)
        self.priority_team_opt.setDisabled(value)
        self.team_info_card.setEnabled(value)

    def _on_team_info_changed(self, team: PredefinedTeamInfo) -> None:
        """
        Update manually selected team
        """
        if self.chosen_config is None:
            return
        self.chosen_config.team_info = team.agent_id_list

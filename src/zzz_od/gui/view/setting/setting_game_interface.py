from PySide6.QtWidgets import QWidget
from qfluentwidgets import FluentIcon, InfoBar, PushButton, SettingCardGroup

from one_dragon.base.config.basic_game_config import (
    FullScreenEnum,
    MonitorEnum,
    ScreenSizeEnum,
    TypeInputWay,
)
from one_dragon.base.controller.pc_button import pc_button_utils
from one_dragon.base.controller.pc_button.ds4_button_controller import Ds4ButtonEnum
from one_dragon.base.controller.pc_button.xbox_button_controller import XboxButtonEnum
from one_dragon.utils import cmd_utils
from one_dragon.utils.i18_utils import gt
from one_dragon_qt.widgets.column import Column
from one_dragon_qt.widgets.combo_box import ComboBox
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import (
    ComboBoxSettingCard,
)
from one_dragon_qt.widgets.setting_card.expand_setting_card_group import (
    ExpandSettingCardGroup,
)
from one_dragon_qt.widgets.setting_card.gamepad_action_key_card import (
    GamepadActionKeyCard,
)
from one_dragon_qt.widgets.setting_card.key_setting_card import KeySettingCard
from one_dragon_qt.widgets.setting_card.multi_push_setting_card import (
    MultiPushSettingCard,
)
from one_dragon_qt.widgets.setting_card.spin_box_setting_card import (
    DoubleSpinBoxSettingCard,
)
from one_dragon_qt.widgets.setting_card.switch_setting_card import SwitchSettingCard
from one_dragon_qt.widgets.setting_card.text_setting_card import TextSettingCard
from one_dragon_qt.widgets.setting_card.help_card import HelpCard
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from zzz_od.config.game_config import (
    ControlMethodEnum,
    GameKeyAction,
    GamepadActionEnum,
    GamepadTypeEnum,
)
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng


class SettingGameInterface(VerticalScrollInterface):

    def __init__(self, ctx: ZContext, parent=None):
        self.ctx: ZContext = ctx

        VerticalScrollInterface.__init__(
            self,
            object_name='setting_game_interface',
            content_widget=None, parent=parent,
            nav_text_cn=Lng.UI_GAME_SETTINGS
        )
        self.ctx: ZContext = ctx

    def get_content_widget(self) -> QWidget:
        content_widget = Column()

        self.help_opt = HelpCard(
            url='https://one-dragon.com/zzz/zh/setting_game.html',
            title=gt(Lng.UI_K_AB558285EE),
            content=gt(Lng.UI_K_A87AD1F94C),
        )
        content_widget.add_widget(self.help_opt)

        content_widget.add_widget(self._get_basic_group())
        content_widget.add_widget(self._get_key_settings_group())
        content_widget.add_stretch(1)

        return content_widget

    def _get_basic_group(self) -> QWidget:
        basic_group = SettingCardGroup(gt(Lng.UI_GAME_BASIC))

        self.input_way_opt = ComboBoxSettingCard(icon=FluentIcon.CLIPPING_TOOL, title=gt(Lng.UI_INPUT_METHOD),
                                                 options_enum=TypeInputWay)
        basic_group.addSettingCard(self.input_way_opt)

        basic_group.addSettingCard(self._get_background_mode_group())

        self.hdr_btn_enable = PushButton(text=gt(Lng.UI_K_35B2F5A67C), icon=FluentIcon.SETTING, parent=self)
        self.hdr_btn_enable.clicked.connect(self._on_hdr_enable_clicked)
        self.hdr_btn_disable = PushButton(text=gt(Lng.UI_K_2AB15A00FE), icon=FluentIcon.SETTING, parent=self)
        self.hdr_btn_disable.clicked.connect(self._on_hdr_disable_clicked)
        self.hdr_btn = MultiPushSettingCard(icon=FluentIcon.SETTING, title=gt(Lng.UI_TOGGLE_HDR_STATUS),
                                            content=gt(Lng.UI_ONLY_AFFECTS_MANUAL_GAME_LAUNCH_ONEDRAGON_WILL_A),
                                            btn_list=[self.hdr_btn_disable, self.hdr_btn_enable])
        basic_group.addSettingCard(self.hdr_btn)

        basic_group.addSettingCard(self._get_launch_argument_group())

        return basic_group

    def _get_background_mode_group(self) -> ExpandSettingCardGroup:
        """Background mode toggle + controller action button configuration group (one set for Xbox and DS4 each)."""
        background_group = ExpandSettingCardGroup(
            icon=FluentIcon.ROBOT,
            title=gt(Lng.UI_K_C34D6B3981),
            content=gt(Lng.UI_K_A3588867E4),
        )

        self.background_mode_switch = SwitchSettingCard(
            icon=FluentIcon.ROBOT, title=gt(Lng.UI_K_C34D6B3981),
        )
        self.background_mode_switch.value_changed.connect(self._on_background_mode_changed)
        background_group.addHeaderWidget(self.background_mode_switch.btn)

        self.background_gamepad_type_opt = ComboBoxSettingCard(
            icon=FluentIcon.GAME, title=gt(Lng.UI_K_3837ABE638),
            options_enum=GamepadTypeEnum,
        )
        self.background_gamepad_type_opt.value_changed.connect(self._toggle_action_cards)
        background_group.addHeaderWidget(self.background_gamepad_type_opt.combo_box)

        self.mouse_flash_duration_opt = DoubleSpinBoxSettingCard(
            icon=FluentIcon.SPEED_HIGH, title=gt(Lng.UI_K_AE0056A969),
            content=gt(Lng.UI_K_B5429C69D2),
            minimum=0.01, maximum=0.2, step=0.01,
        )
        background_group.addSettingCard(self.mouse_flash_duration_opt)

        # Xbox
        self._xbox_action_cards: dict[str, GamepadActionKeyCard] = {}
        for action in GamepadActionEnum:
            action_name: str = action.value.value
            if not action_name:
                continue
            card = GamepadActionKeyCard(
                icon=FluentIcon.GAME,
                title=action.value.ui_text,
                modifier_enum=XboxButtonEnum,
                button_enum=XboxButtonEnum,
            )
            self._xbox_action_cards[action_name] = card
            background_group.addSettingCard(card)

        # DS4
        self._ds4_action_cards: dict[str, GamepadActionKeyCard] = {}
        for action in GamepadActionEnum:
            action_name: str = action.value.value
            if not action_name:
                continue
            card = GamepadActionKeyCard(
                icon=FluentIcon.GAME,
                title=action.value.ui_text,
                modifier_enum=Ds4ButtonEnum,
                button_enum=Ds4ButtonEnum,
            )
            self._ds4_action_cards[action_name] = card
            background_group.addSettingCard(card)

        return background_group

    def _get_launch_argument_group(self) -> QWidget:
        launch_argument_group = ExpandSettingCardGroup(icon=FluentIcon.SETTING, title=gt(Lng.UI_LAUNCH_PARAMETERS))

        self.launch_argument_switch = SwitchSettingCard(icon=FluentIcon.SETTING, title=gt(Lng.UI_LAUNCH_PARAMETERS))
        launch_argument_group.addHeaderWidget(self.launch_argument_switch.btn)

        self.screen_size_opt = ComboBoxSettingCard(icon=FluentIcon.FIT_PAGE, title=gt(Lng.UI_WINDOW_SIZE), options_enum=ScreenSizeEnum)
        launch_argument_group.addSettingCard(self.screen_size_opt)

        self.full_screen_opt = ComboBoxSettingCard(icon=FluentIcon.FULL_SCREEN, title=gt(Lng.UI_FULLSCREEN), options_enum=FullScreenEnum)
        launch_argument_group.addSettingCard(self.full_screen_opt)

        self.popup_window_switch = SwitchSettingCard(icon=FluentIcon.LAYOUT, title=gt(Lng.UI_BORDERLESS_WINDOW))
        launch_argument_group.addSettingCard(self.popup_window_switch)

        self.monitor_opt = ComboBoxSettingCard(icon=FluentIcon.COPY, title=gt(Lng.UI_MONITOR_INDEX), options_enum=MonitorEnum)
        launch_argument_group.addSettingCard(self.monitor_opt)

        self.launch_argument_advance = TextSettingCard(
            icon=FluentIcon.COMMAND_PROMPT,
            title=gt(Lng.UI_ADVANCED_PARAMETERS),
            input_placeholder=gt("If you don't know what this is for, leave it blank")
        )
        launch_argument_group.addSettingCard(self.launch_argument_advance)

        return launch_argument_group

    def _get_key_settings_group(self) -> QWidget:
        key_settings_group = SettingCardGroup(gt(Lng.UI_K_A8DA52E1F9))

        self.control_method_opt = ComboBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_K_998480D0FC),
                                                      content=gt(Lng.UI_K_87B89D2662),
                                                      options_enum=ControlMethodEnum)
        self.control_method_opt.value_changed.connect(self._on_control_method_changed)
        key_settings_group.addSettingCard(self.control_method_opt)

        self._keyboard_group = self._get_keyboard_group()
        self._gamepad_group = self._get_gamepad_group()
        key_settings_group.addSettingCard(self._keyboard_group)
        key_settings_group.addSettingCard(self._gamepad_group)

        return key_settings_group

    def _get_keyboard_group(self) -> ExpandSettingCardGroup:
        key_group = ExpandSettingCardGroup(icon=FluentIcon.GAME, title=gt(Lng.UI_K_6801B1FBE0))

        self._key_cards: dict[GameKeyAction, KeySettingCard] = {}
        for action in GameKeyAction:
            card = KeySettingCard(icon=FluentIcon.GAME, title=action.value.label)
            key_group.addSettingCard(card)
            self._key_cards[action] = card

        return key_group

    def _get_gamepad_group(self) -> ExpandSettingCardGroup:
        gamepad_group = ExpandSettingCardGroup(icon=FluentIcon.GAME, title=gt(Lng.UI_GAMEPAD_KEYS))

        gamepad_display_combo = ComboBox()
        gamepad_display_combo.set_items([GamepadTypeEnum.XBOX.value, GamepadTypeEnum.DS4.value])
        gamepad_display_combo.currentIndexChanged.connect(self._toggle_gamepad_cards)
        gamepad_group.addHeaderWidget(gamepad_display_combo)

        # xbox
        self.xbox_key_press_time_opt = DoubleSpinBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_SINGLE_KEY_DURATION_SECONDS),
                                                                content=gt(Lng.UI_K_BFF8D2C53F))
        gamepad_group.addSettingCard(self.xbox_key_press_time_opt)

        self._xbox_cards: dict[GameKeyAction, ComboBoxSettingCard] = {}
        for action in GameKeyAction:
            card = ComboBoxSettingCard(icon=FluentIcon.GAME, title=action.value.label, options_enum=XboxButtonEnum)
            gamepad_group.addSettingCard(card)
            self._xbox_cards[action] = card

        # ds4
        self.ds4_key_press_time_opt = DoubleSpinBoxSettingCard(icon=FluentIcon.GAME, title=gt(Lng.UI_SINGLE_KEY_DURATION_SECONDS),
                                                               content=gt(Lng.UI_K_BFF8D2C53F))
        gamepad_group.addSettingCard(self.ds4_key_press_time_opt)

        self._ds4_cards: dict[GameKeyAction, ComboBoxSettingCard] = {}
        for action in GameKeyAction:
            card = ComboBoxSettingCard(icon=FluentIcon.GAME, title=action.value.label, options_enum=Ds4ButtonEnum)
            gamepad_group.addSettingCard(card)
            self._ds4_cards[action] = card

        gamepad_display_combo.setCurrentIndex(0)

        return gamepad_group

    def on_interface_shown(self) -> None:
        VerticalScrollInterface.on_interface_shown(self)

        self.input_way_opt.init_with_adapter(self.ctx.game_config.type_input_way_adapter)

        self.background_mode_switch.init_with_adapter(self.ctx.game_config.get_prop_adapter('background_mode'))
        self.background_gamepad_type_opt.init_with_adapter(self.ctx.game_config.get_prop_adapter('background_gamepad_type'))
        self.mouse_flash_duration_opt.init_with_adapter(self.ctx.game_config.get_prop_adapter('mouse_flash_duration'))
        for action_name, card in self._xbox_action_cards.items():
            card.init_with_adapter(self.ctx.game_config.get_prop_adapter(f'xbox_action_{action_name}'))
        for action_name, card in self._ds4_action_cards.items():
            card.init_with_adapter(self.ctx.game_config.get_prop_adapter(f'ds4_action_{action_name}'))
        self._toggle_action_cards()

        self.launch_argument_switch.init_with_adapter(self.ctx.game_config.get_prop_adapter('launch_argument'))
        self.screen_size_opt.init_with_adapter(self.ctx.game_config.get_prop_adapter('screen_size'))
        self.full_screen_opt.init_with_adapter(self.ctx.game_config.get_prop_adapter('full_screen'))
        self.popup_window_switch.init_with_adapter(self.ctx.game_config.get_prop_adapter('popup_window'))
        self.monitor_opt.init_with_adapter(self.ctx.game_config.get_prop_adapter('monitor'))
        self.launch_argument_advance.init_with_adapter(self.ctx.game_config.get_prop_adapter('launch_argument_advance'))

        self.control_method_opt.init_with_adapter(self.ctx.game_config.get_prop_adapter('control_method'))

        for action, card in self._key_cards.items():
            card.init_with_adapter(self.ctx.game_config.get_prop_adapter(f'key_{action.value.value}'))

        self.xbox_key_press_time_opt.init_with_adapter(self.ctx.game_config.get_prop_adapter('xbox_key_press_time'))
        for action, card in self._xbox_cards.items():
            card.init_with_adapter(self.ctx.game_config.get_prop_adapter(f'xbox_key_{action.value.value}'))

        self.ds4_key_press_time_opt.init_with_adapter(self.ctx.game_config.get_prop_adapter('ds4_key_press_time'))
        for action, card in self._ds4_cards.items():
            card.init_with_adapter(self.ctx.game_config.get_prop_adapter(f'ds4_key_{action.value.value}'))

    def _toggle_gamepad_cards(self, index: int) -> None:
        """Xbox/DS4"""
        is_xbox = index == 0

        self.xbox_key_press_time_opt.setVisible(is_xbox)
        for card in self._xbox_cards.values():
            card.setVisible(is_xbox)

        self.ds4_key_press_time_opt.setVisible(not is_xbox)
        for card in self._ds4_cards.values():
            card.setVisible(not is_xbox)

    def _toggle_action_cards(self) -> None:
        """Toggle visibility of Xbox/DS4 action button cards based on configuration."""
        is_xbox = self.ctx.game_config.background_gamepad_type == GamepadTypeEnum.XBOX.value.value
        for card in self._xbox_action_cards.values():
            card.setVisible(is_xbox)
        for card in self._ds4_action_cards.values():
            card.setVisible(not is_xbox)

    def _on_background_mode_changed(self, value: bool) -> None:
        """Check if vgamepad is available when the background mode toggle changes."""
        if value and not pc_button_utils.is_vgamepad_installed():
            self.background_mode_switch.setValue(False, emit_signal=False)
            self.ctx.game_config.background_mode = False
            InfoBar.warning(
                title=gt(Lng.UI_K_305040D59B),
                content=gt(Lng.UI_K_785DF77382),
                parent=self, duration=5000,
            )

    def _on_control_method_changed(self, _index: int, value: str) -> None:
        """Check if vgamepad is available when the control method changes."""
        if value != ControlMethodEnum.KEYBOARD.value.value and not pc_button_utils.is_vgamepad_installed():
            self.control_method_opt.setValue(ControlMethodEnum.KEYBOARD.value.value, emit_signal=False)
            self.ctx.game_config.control_method = ControlMethodEnum.KEYBOARD.value.value
            InfoBar.warning(
                title=gt(Lng.UI_K_F176E4587A),
                content=gt(Lng.UI_K_785DF77382),
                parent=self, duration=5000,
            )

    def _on_hdr_enable_clicked(self) -> None:
        self.hdr_btn_enable.setEnabled(False)
        self.hdr_btn_disable.setEnabled(True)
        cmd_utils.run_command(['reg', 'add', 'HKCU\\Software\\Microsoft\\DirectX\\UserGpuPreferences',
                               '/v', self.ctx.game_account_config.game_path, '/d', 'AutoHDREnable=2097;', '/f'])

    def _on_hdr_disable_clicked(self) -> None:
        self.hdr_btn_disable.setEnabled(False)
        self.hdr_btn_enable.setEnabled(True)
        cmd_utils.run_command(['reg', 'add', 'HKCU\\Software\\Microsoft\\DirectX\\UserGpuPreferences',
                               '/v', self.ctx.game_account_config.game_path, '/d', 'AutoHDREnable=2096;', '/f'])

from enum import Enum

from one_dragon.base.config.basic_game_config import BasicGameConfig
from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.controller.pc_button.ds4_button_controller import Ds4ButtonEnum
from one_dragon.base.controller.pc_button.xbox_button_controller import XboxButtonEnum
from one_dragon.i18n import Lng


class ControlMethodEnum(Enum):

    KEYBOARD = ConfigItem(Lng.UI_K_9FBE696BC3, 'keyboard')
    XBOX = ConfigItem('Xbox', 'xbox')
    DS4 = ConfigItem('DS4', 'ds4')


class GamepadTypeEnum(Enum):

    XBOX = ConfigItem('Xbox', 'xbox')
    DS4 = ConfigItem('DS4', 'ds4')


class GamepadActionEnum(Enum):
    """
    Logical action that replaces clicking with gamepad keys in background mode.

    value is ConfigItem(display_name, stored_value).
    The gamepad_key in the screen area references the stored value.
    """

    MENU = ConfigItem(Lng.UI_K_4CCBDC5301, 'menu')
    MAP = ConfigItem(Lng.UI_K_823EA45C67, 'map')
    MINIMAP = ConfigItem(Lng.UI_K_073E5D8107, 'minimap')
    COMPENDIUM = ConfigItem(Lng.UI_K_F9AC8D4741, 'compendium')
    GUIDE = ConfigItem(Lng.UI_K_E459C63414, 'function_menu')


class GameKeyAction(Enum):
    """Game key action"""

    INTERACT = ConfigItem(Lng.OP_INTERACT, 'interact')
    NORMAL_ATTACK = ConfigItem(Lng.UI_NORMAL_ATTACK, 'normal_attack')
    DODGE = ConfigItem(Lng.UI_DODGE, 'dodge')
    SWITCH_NEXT = ConfigItem(Lng.UI_SWITCH_CHARACTER_NEXT, 'switch_next')
    SWITCH_PREV = ConfigItem(Lng.UI_SWITCH_CHARACTER_PREVIOUS, 'switch_prev')
    SPECIAL_ATTACK = ConfigItem(Lng.UI_SPECIAL_ATTACK, 'special_attack')
    ULTIMATE = ConfigItem(Lng.UI_ULTIMATE, 'ultimate')
    CHAIN_LEFT = ConfigItem(Lng.UI_CHAIN_ATTACK_LEFT, 'chain_left')
    CHAIN_RIGHT = ConfigItem(Lng.UI_CHAIN_ATTACK_RIGHT, 'chain_right')
    MOVE_W = ConfigItem(Lng.UI_MOVE_FORWARD, 'move_w')
    MOVE_S = ConfigItem(Lng.UI_MOVE_BACKWARD, 'move_s')
    MOVE_A = ConfigItem(Lng.UI_MOVE_LEFT, 'move_a')
    MOVE_D = ConfigItem(Lng.UI_MOVE_RIGHT, 'move_d')
    LOCK = ConfigItem(Lng.UI_LOCK_ENEMY, 'lock')
    CHAIN_CANCEL = ConfigItem(Lng.UI_CHAIN_ATTACK_CANCEL, 'chain_cancel')


# ：{prefix: {action_value: default}}
_KEY_DEFAULTS: dict[str, dict[str, str]] = {
    'key': {
        'interact': 'f',
        'normal_attack': 'mouse_left',
        'dodge': 'shift',
        'switch_next': 'space',
        'switch_prev': 'c',
        'special_attack': 'e',
        'ultimate': 'q',
        'chain_left': 'q',
        'chain_right': 'e',
        'move_w': 'w',
        'move_s': 's',
        'move_a': 'a',
        'move_d': 'd',
        'lock': 'mouse_middle',
        'chain_cancel': 'mouse_middle',
    },
    'xbox_key': {
        'interact': XboxButtonEnum.A.value.value,
        'normal_attack': XboxButtonEnum.X.value.value,
        'dodge': XboxButtonEnum.A.value.value,
        'switch_next': XboxButtonEnum.RB.value.value,
        'switch_prev': XboxButtonEnum.LB.value.value,
        'special_attack': XboxButtonEnum.Y.value.value,
        'ultimate': XboxButtonEnum.RT.value.value,
        'chain_left': XboxButtonEnum.LB.value.value,
        'chain_right': XboxButtonEnum.RB.value.value,
        'move_w': XboxButtonEnum.L_STICK_W.value.value,
        'move_s': XboxButtonEnum.L_STICK_S.value.value,
        'move_a': XboxButtonEnum.L_STICK_A.value.value,
        'move_d': XboxButtonEnum.L_STICK_D.value.value,
        'lock': XboxButtonEnum.R_THUMB.value.value,
        'chain_cancel': XboxButtonEnum.A.value.value,
    },
    'ds4_key': {
        'interact': Ds4ButtonEnum.CROSS.value.value,
        'normal_attack': Ds4ButtonEnum.SQUARE.value.value,
        'dodge': Ds4ButtonEnum.CROSS.value.value,
        'switch_next': Ds4ButtonEnum.R1.value.value,
        'switch_prev': Ds4ButtonEnum.L1.value.value,
        'special_attack': Ds4ButtonEnum.TRIANGLE.value.value,
        'ultimate': Ds4ButtonEnum.R2.value.value,
        'chain_left': Ds4ButtonEnum.L1.value.value,
        'chain_right': Ds4ButtonEnum.R1.value.value,
        'move_w': Ds4ButtonEnum.L_STICK_W.value.value,
        'move_s': Ds4ButtonEnum.L_STICK_S.value.value,
        'move_a': Ds4ButtonEnum.L_STICK_A.value.value,
        'move_d': Ds4ButtonEnum.L_STICK_D.value.value,
        'lock': Ds4ButtonEnum.R_THUMB.value.value,
        'chain_cancel': Ds4ButtonEnum.CROSS.value.value,
    },
}

# ：{prefix: {action_value: default}}
_ACTION_KEY_DEFAULTS: dict[str, dict[str, list[str]]] = {
    'xbox_action': {
        'menu': [XboxButtonEnum.START.value.value],
        'map': [XboxButtonEnum.DPAD_RIGHT.value.value],
        'minimap': [XboxButtonEnum.BACK.value.value],
        'compendium': [XboxButtonEnum.LT.value.value, XboxButtonEnum.A.value.value],
        'function_menu': [XboxButtonEnum.LT.value.value, XboxButtonEnum.START.value.value],
    },
    'ds4_action': {
        'menu': [Ds4ButtonEnum.OPTIONS.value.value],
        'map': [Ds4ButtonEnum.DPAD_RIGHT.value.value],
        'minimap': [Ds4ButtonEnum.TOUCHPAD.value.value],
        'compendium': [Ds4ButtonEnum.L2.value.value, Ds4ButtonEnum.CROSS.value.value],
        'function_menu': [Ds4ButtonEnum.L2.value.value, Ds4ButtonEnum.OPTIONS.value.value],
    },
}


def _with_key_properties(cls):
    """_KEY_DEFAULTS  _ACTION_KEY_DEFAULTS  property"""

    def _create_getter(name: str, default_value: str):
        def getter(self) -> str:
            return self.get(name, default_value)
        return getter

    def _create_setter(name: str):
        def setter(self, new_value: str) -> None:
            self.update(name, new_value)
        return setter

    for prefix, defaults in _KEY_DEFAULTS.items():
        for action in GameKeyAction:
            prop_name = f'{prefix}_{action.value.value}'
            default = defaults[action.value.value]
            prop = property(_create_getter(prop_name, default), _create_setter(prop_name))
            setattr(cls, prop_name, prop)

    for prefix, defaults in _ACTION_KEY_DEFAULTS.items():
        for action in GamepadActionEnum:
            prop_name = f'{prefix}_{action.value.value}'
            default = defaults[action.value.value]
            prop = property(_create_getter(prop_name, default), _create_setter(prop_name))
            setattr(cls, prop_name, prop)

    return cls


@_with_key_properties
class GameConfig(BasicGameConfig):

    # → （）
    _LEGACY_GAMEPAD_KEYS: dict[str, str] = {
        **{f'xbox_{i}': k for i, k in enumerate([
            'xbox_a', 'xbox_b', 'xbox_x', 'xbox_y',
            'xbox_lt', 'xbox_rt', 'xbox_lb', 'xbox_rb',
            'xbox_ls_up', 'xbox_ls_down', 'xbox_ls_left', 'xbox_ls_right',
            'xbox_l_thumb', 'xbox_r_thumb',
        ])},
        **{f'ds4_{i}': k for i, k in enumerate([
            'ds4_cross', 'ds4_circle', 'ds4_square', 'ds4_triangle',
            'ds4_l2', 'ds4_r2', 'ds4_l1', 'ds4_r1',
            'ds4_ls_up', 'ds4_ls_down', 'ds4_ls_left', 'ds4_ls_right',
            'ds4_l_thumb', 'ds4_r_thumb',
        ])},
    }

    def __init__(self, instance_idx: int):
        BasicGameConfig.__init__(self, instance_idx)
        # TODO  2026-9
        self._migrate_legacy_keys()
        self._migrate_legacy_gamepad_keys()

    def _migrate_legacy_keys(self) -> None:
        """Migrate legacy key names to new key names."""
        _RENAMES = {'gamepad_type': 'control_method'}
        for old_key, new_key in _RENAMES.items():
            old_val = self.get(old_key)
            if old_val is not None and self.get(new_key) is None:
                self.update(new_key, old_val)
                self.update(old_key, None)

    def _migrate_legacy_gamepad_keys(self) -> None:
        """Migrate all legacy numeric format gamepad key configurations at once during initialization."""
        for prefix in ('xbox_key', 'ds4_key'):
            for action in GameKeyAction:
                prop = f'{prefix}_{action.value.value}'
                value = self.get(prop, '')
                if not value:
                    continue
                migrated = '+'.join(
                    self._LEGACY_GAMEPAD_KEYS.get(p, p) for p in value.split('+')
                )
                if migrated != value:
                    self.update(prop, migrated)

    @property
    def control_method(self) -> str:
        return self.get('control_method', ControlMethodEnum.KEYBOARD.value.value)

    @control_method.setter
    def control_method(self, new_value: str) -> None:
        self.update('control_method', new_value)

    @property
    def xbox_key_press_time(self) -> float:
        return self.get('xbox_key_press_time', 0.02)

    @xbox_key_press_time.setter
    def xbox_key_press_time(self, new_value: float) -> None:
        self.update('xbox_key_press_time', new_value)

    @property
    def ds4_key_press_time(self) -> float:
        return self.get('ds4_key_press_time', 0.02)

    @ds4_key_press_time.setter
    def ds4_key_press_time(self, new_value: float) -> None:
        self.update('ds4_key_press_time', new_value)

    @property
    def background_mode(self) -> bool:
        return self.get('background_mode', False)

    @background_mode.setter
    def background_mode(self, new_value: bool) -> None:
        self.update('background_mode', new_value)

    @property
    def background_gamepad_type(self) -> str:
        return self.get('background_gamepad_type', GamepadTypeEnum.XBOX.value.value)

    @background_gamepad_type.setter
    def background_gamepad_type(self, new_value: str) -> None:
        self.update('background_gamepad_type', new_value)

    @property
    def mouse_flash_duration(self) -> float:
        """Wait time per step (seconds) when switching between background mode and keyboard/mouse mode."""
        return self.get('mouse_flash_duration', 0.05)

    @mouse_flash_duration.setter
    def mouse_flash_duration(self, new_value: float) -> None:
        self.update('mouse_flash_duration', new_value)

    def get_action_keys(self, control_method: str) -> dict[str, str]:
        """
        Get key mappings for the specified control method.

        Args:
            control_method: ControlMethodEnum value, e.g. 'keyboard' / 'xbox' / 'ds4'.

        Returns:
            {action_name: key_value}, e.g. {'dodge': 'shift', 'interact': 'f', ...}
        """
        prefix = 'key' if control_method == 'keyboard' else f'{control_method}_key'
        return {
            action.value.value: getattr(self, f'{prefix}_{action.value.value}')
            for action in GameKeyAction
        }

    def get_gamepad_action_keys(self, gamepad_type: str | None = None) -> dict[str, list[str]]:
        """
        Get background mode action to actual key mapping for the specified gamepad type.

        Args:
            gamepad_type: GamepadTypeEnum value, e.g. 'xbox' / 'ds4'.
                          If None, use the current configured background_gamepad_type.

        Returns:
            {action_name: [key, ...]}
        """
        if gamepad_type is None:
            gamepad_type = self.background_gamepad_type
        result: dict[str, list[str]] = {}
        for action in GamepadActionEnum:
            action_name: str = action.value.value
            if not action_name:
                continue
            prop_name = f'{gamepad_type}_action_{action_name}'
            value = getattr(self, prop_name, [])
            if value:
                result[action_name] = value
        return result

    @property
    def original_hdr_value(self) -> str:
        return self.get('original_hdr_value', '')

    @original_hdr_value.setter
    def original_hdr_value(self, new_value: str) -> None:
        self.update('original_hdr_value', new_value)

    @property
    def turn_dx(self) -> float:
        """Pixel distance to move per degree when turning."""
        return self.get('turn_dx', -5.5)  # （X）3

    @turn_dx.setter
    def turn_dx(self, new_value: float):
        self.update('turn_dx', new_value)

    @property
    def gamepad_turn_speed(self) -> float:
        """Equivalent mouse pixel distance per second when right stick is fully deflected in background gamepad mode."""
        return self.get('gamepad_turn_speed', 1000)

    @gamepad_turn_speed.setter
    def gamepad_turn_speed(self, new_value: float):
        self.update('gamepad_turn_speed', new_value)

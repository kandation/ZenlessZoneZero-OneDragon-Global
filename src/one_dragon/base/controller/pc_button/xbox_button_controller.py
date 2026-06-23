from enum import Enum

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.controller.pc_button import pc_button_utils
from one_dragon.base.controller.pc_button.virtual_gamepad_controller import (
    VirtualGamepadController,
)
from one_dragon.i18n import Lng


class XboxButtonEnum(Enum):

    A = ConfigItem('A', 'xbox_a')
    B = ConfigItem('B', 'xbox_b')
    X = ConfigItem('X', 'xbox_x')
    Y = ConfigItem('Y', 'xbox_y')
    LT = ConfigItem('LT', 'xbox_lt')
    RT = ConfigItem('RT', 'xbox_rt')
    LB = ConfigItem('LB', 'xbox_lb')
    RB = ConfigItem('RB', 'xbox_rb')
    L_STICK_W = ConfigItem(Lng.UI_K_60D8DA8DAA, 'xbox_ls_up')
    L_STICK_S = ConfigItem(Lng.UI_K_E34AFD00A8, 'xbox_ls_down')
    L_STICK_A = ConfigItem(Lng.UI_K_E4E62348C9, 'xbox_ls_left')
    L_STICK_D = ConfigItem(Lng.UI_K_79AE67A973, 'xbox_ls_right')
    L_THUMB = ConfigItem(Lng.UI_K_07CBB27827, 'xbox_l_thumb')
    R_THUMB = ConfigItem(Lng.UI_K_FD4FD2AC16, 'xbox_r_thumb')
    DPAD_UP = ConfigItem(Lng.UI_K_E8F9190B28, 'xbox_dpad_up')
    DPAD_DOWN = ConfigItem(Lng.UI_K_7810A7B0C1, 'xbox_dpad_down')
    DPAD_LEFT = ConfigItem(Lng.UI_K_4BDC2B6445, 'xbox_dpad_left')
    DPAD_RIGHT = ConfigItem(Lng.UI_K_78ABB3E7E1, 'xbox_dpad_right')
    START = ConfigItem('START', 'xbox_start')
    BACK = ConfigItem('BACK', 'xbox_back')
    R_STICK_W = ConfigItem(Lng.UI_K_6F9CAFFDE0, 'xbox_rs_up')
    R_STICK_S = ConfigItem(Lng.UI_K_E9665DE0C1, 'xbox_rs_down')
    R_STICK_A = ConfigItem(Lng.UI_K_7AEB4B099F, 'xbox_rs_left')
    R_STICK_D = ConfigItem(Lng.UI_K_C1AAA2D279, 'xbox_rs_right')
    GUIDE = ConfigItem('GUIDE', 'xbox_guide')


class XboxButtonController(VirtualGamepadController):

    def __init__(self) -> None:
        VirtualGamepadController.__init__(self)
        if not pc_button_utils.is_vgamepad_installed():
            return

        import vgamepad as vg
        self.pad = vg.VX360Gamepad()
        btn = vg.XUSB_BUTTON

        # See code.
        for key, const in [
            ('xbox_a', btn.XUSB_GAMEPAD_A),
            ('xbox_b', btn.XUSB_GAMEPAD_B),
            ('xbox_x', btn.XUSB_GAMEPAD_X),
            ('xbox_y', btn.XUSB_GAMEPAD_Y),
            ('xbox_lb', btn.XUSB_GAMEPAD_LEFT_SHOULDER),
            ('xbox_rb', btn.XUSB_GAMEPAD_RIGHT_SHOULDER),
            ('xbox_l_thumb', btn.XUSB_GAMEPAD_LEFT_THUMB),
            ('xbox_r_thumb', btn.XUSB_GAMEPAD_RIGHT_THUMB),
            ('xbox_dpad_up', btn.XUSB_GAMEPAD_DPAD_UP),
            ('xbox_dpad_down', btn.XUSB_GAMEPAD_DPAD_DOWN),
            ('xbox_dpad_left', btn.XUSB_GAMEPAD_DPAD_LEFT),
            ('xbox_dpad_right', btn.XUSB_GAMEPAD_DPAD_RIGHT),
            ('xbox_start', btn.XUSB_GAMEPAD_START),
            ('xbox_back', btn.XUSB_GAMEPAD_BACK),
            ('xbox_guide', btn.XUSB_GAMEPAD_GUIDE),
        ]:
            self._register_button(key, const)

        # See code.
        self._register_trigger('xbox_lt', left=True)
        self._register_trigger('xbox_rt', left=False)

        # See code.
        for key, x, y in [
            ('xbox_ls_up', 0, 1), ('xbox_ls_down', 0, -1),
            ('xbox_ls_left', -1, 0), ('xbox_ls_right', 1, 0),
        ]:
            self._register_stick(key, stick='left', x=x, y=y)

        # See code.
        for key, x, y in [
            ('xbox_rs_up', 0, 1), ('xbox_rs_down', 0, -1),
            ('xbox_rs_left', -1, 0), ('xbox_rs_right', 1, 0),
        ]:
            self._register_stick(key, stick='right', x=x, y=y)

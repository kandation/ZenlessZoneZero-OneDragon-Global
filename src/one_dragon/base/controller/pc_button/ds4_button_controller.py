from enum import Enum

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.controller.pc_button import pc_button_utils
from one_dragon.base.controller.pc_button.virtual_gamepad_controller import (
    VirtualGamepadController,
)
from one_dragon.i18n import Lng


class Ds4ButtonEnum(Enum):

    CROSS = ConfigItem('✕', 'ds4_cross')
    CIRCLE = ConfigItem('○', 'ds4_circle')
    SQUARE = ConfigItem('□', 'ds4_square')
    TRIANGLE = ConfigItem('△', 'ds4_triangle')
    L2 = ConfigItem('L2', 'ds4_l2')
    R2 = ConfigItem('R2', 'ds4_r2')
    L1 = ConfigItem('L1', 'ds4_l1')
    R1 = ConfigItem('R1', 'ds4_r1')
    L_STICK_W = ConfigItem(Lng.UI_K_60D8DA8DAA, 'ds4_ls_up')
    L_STICK_S = ConfigItem(Lng.UI_K_E34AFD00A8, 'ds4_ls_down')
    L_STICK_A = ConfigItem(Lng.UI_K_E4E62348C9, 'ds4_ls_left')
    L_STICK_D = ConfigItem(Lng.UI_K_79AE67A973, 'ds4_ls_right')
    L_THUMB = ConfigItem(Lng.UI_K_07CBB27827, 'ds4_l_thumb')
    R_THUMB = ConfigItem(Lng.UI_K_FD4FD2AC16, 'ds4_r_thumb')
    DPAD_UP = ConfigItem(Lng.UI_K_E8F9190B28, 'ds4_dpad_up')
    DPAD_DOWN = ConfigItem(Lng.UI_K_7810A7B0C1, 'ds4_dpad_down')
    DPAD_LEFT = ConfigItem(Lng.UI_K_4BDC2B6445, 'ds4_dpad_left')
    DPAD_RIGHT = ConfigItem(Lng.UI_K_78ABB3E7E1, 'ds4_dpad_right')
    OPTIONS = ConfigItem('OPTIONS', 'ds4_options')
    SHARE = ConfigItem('SHARE', 'ds4_share')
    TOUCHPAD = ConfigItem(Lng.UI_K_DD502C13F3, 'ds4_touchpad')
    R_STICK_W = ConfigItem(Lng.UI_K_6F9CAFFDE0, 'ds4_rs_up')
    R_STICK_S = ConfigItem(Lng.UI_K_E9665DE0C1, 'ds4_rs_down')
    R_STICK_A = ConfigItem(Lng.UI_K_7AEB4B099F, 'ds4_rs_left')
    R_STICK_D = ConfigItem(Lng.UI_K_C1AAA2D279, 'ds4_rs_right')
    PS = ConfigItem('PS', 'ds4_ps')


class Ds4ButtonController(VirtualGamepadController):

    def __init__(self) -> None:
        VirtualGamepadController.__init__(self)
        if not pc_button_utils.is_vgamepad_installed():
            return

        import vgamepad as vg
        self.pad = vg.VDS4Gamepad()
        btn = vg.DS4_BUTTONS
        dpad = vg.DS4_DPAD_DIRECTIONS
        special = vg.DS4_SPECIAL_BUTTONS

        # See code.
        for key, const in [
            ('ds4_cross', btn.DS4_BUTTON_CROSS),
            ('ds4_circle', btn.DS4_BUTTON_CIRCLE),
            ('ds4_square', btn.DS4_BUTTON_SQUARE),
            ('ds4_triangle', btn.DS4_BUTTON_TRIANGLE),
            ('ds4_l1', btn.DS4_BUTTON_SHOULDER_LEFT),
            ('ds4_r1', btn.DS4_BUTTON_SHOULDER_RIGHT),
            ('ds4_l_thumb', btn.DS4_BUTTON_THUMB_LEFT),
            ('ds4_r_thumb', btn.DS4_BUTTON_THUMB_RIGHT),
            ('ds4_options', btn.DS4_BUTTON_OPTIONS),
            ('ds4_share', btn.DS4_BUTTON_SHARE),
        ]:
            self._register_button(key, const)

        # See code.
        self._register_trigger('ds4_l2', left=True)
        self._register_trigger('ds4_r2', left=False)

        # DPAD（DS4  directional_pad API）
        none_dir = dpad.DS4_BUTTON_DPAD_NONE
        for key, direction in [
            ('ds4_dpad_up', dpad.DS4_BUTTON_DPAD_NORTH),
            ('ds4_dpad_down', dpad.DS4_BUTTON_DPAD_SOUTH),
            ('ds4_dpad_left', dpad.DS4_BUTTON_DPAD_WEST),
            ('ds4_dpad_right', dpad.DS4_BUTTON_DPAD_EAST),
        ]:
            self._key_bindings[key] = (
                lambda d=direction: self.pad.directional_pad(direction=d),
                lambda n=none_dir: self.pad.directional_pad(direction=n),
            )

        # (PS / )
        for key, sb in [
            ('ds4_ps', special.DS4_SPECIAL_BUTTON_PS),
            ('ds4_touchpad', special.DS4_SPECIAL_BUTTON_TOUCHPAD),
        ]:
            self._key_bindings[key] = (
                lambda s=sb: self.pad.press_special_button(special_button=s),
                lambda s=sb: self.pad.release_special_button(special_button=s),
            )

        # See code.
        for key, x, y in [
            ('ds4_ls_up', 0, 1), ('ds4_ls_down', 0, -1),
            ('ds4_ls_left', -1, 0), ('ds4_ls_right', 1, 0),
        ]:
            self._register_stick(key, stick='left', x=x, y=y)

        # See code.
        for key, x, y in [
            ('ds4_rs_up', 0, 1), ('ds4_rs_down', 0, -1),
            ('ds4_rs_left', -1, 0), ('ds4_rs_right', 1, 0),
        ]:
            self._register_stick(key, stick='right', x=x, y=y)

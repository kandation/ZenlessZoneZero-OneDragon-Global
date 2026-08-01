from enum import Enum

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.operation.application.application_config import ApplicationConfig
from zzz_od.application.devtools.screenshot_helper import screenshot_helper_const
from one_dragon.i18n import Lng


class DialogOptionEnum(Enum):

    FIRST = ConfigItem(Lng.UI_K_0B49520022)
    LAST = ConfigItem(Lng.UI_K_2004CD69F1)


class StoryMode(Enum):

    CLICK = ConfigItem(Lng.UI_K_B18B5ADE42)
    AUTO = ConfigItem(Lng.UI_K_562466C5C2)
    SKIP = ConfigItem(Lng.UI_K_2719690008)


class CommissionAssistantConfig(ApplicationConfig):

    def __init__(self, instance_idx: int, group_id: str):
        ApplicationConfig.__init__(
            self,
            app_id=screenshot_helper_const.APP_ID,
            instance_idx=instance_idx,
            group_id=group_id,
        )
        self.OPTION_CLICK_INTERVAL_MIN = 0.1  # (0.2s, pyautogui.click()0.1s)

    @property
    def pause_in_background(self) -> bool:
        return self.get('pause_in_background', True)

    @pause_in_background.setter
    def pause_in_background(self, new_value: bool) -> None:
        self.update('pause_in_background', new_value)

    @property
    def dialog_click_interval(self) -> float:
        return self.get('dialog_click_interval', 0.5)

    @dialog_click_interval.setter
    def dialog_click_interval(self, new_value: float) -> None:
        self.update('dialog_click_interval', new_value)

    @property
    def story_mode(self):
        return self.get('story_mode', StoryMode.CLICK.value.value)

    @story_mode.setter
    def story_mode(self, new_value: str) -> None:
        self.update('story_mode', new_value)

    @property
    def dialog_option(self) -> str:
        return self.get('dialog_option', DialogOptionEnum.LAST.value.value)

    @dialog_option.setter
    def dialog_option(self, new_value: str) -> None:
        self.update('dialog_option', new_value)

    @property
    def dodge_config(self) -> str:
        return self.get('dodge_config', '闪避')

    @dodge_config.setter
    def dodge_config(self, new_value: str) -> None:
        self.update('dodge_config', new_value)

    @property
    def dodge_switch(self) -> str:
        return self.get('dodge_switch', '5')

    @dodge_switch.setter
    def dodge_switch(self, new_value: str) -> None:
        self.update('dodge_switch', new_value)

    @property
    def auto_battle(self) -> str:
        return self.get('auto_battle', '全配队通用')

    @auto_battle.setter
    def auto_battle(self, new_value: str) -> None:
        self.update('auto_battle', new_value)

    @property
    def auto_battle_switch(self) -> str:
        return self.get('auto_battle_switch', '6')

    @auto_battle_switch.setter
    def auto_battle_switch(self, new_value: str) -> None:
        self.update('auto_battle_switch', new_value)

    @property
    def sleep_after_empty_screen(self) -> float:
        return self.get('sleep_after_empty_screen', 0.5)

    @sleep_after_empty_screen.setter
    def sleep_after_empty_screen(self, new_value: float) -> None:
        self.update('sleep_after_empty_screen', new_value)

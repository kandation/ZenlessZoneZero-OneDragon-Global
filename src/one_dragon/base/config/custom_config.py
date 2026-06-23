from enum import Enum

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.config.yaml_config import YamlConfig
from one_dragon.i18n import Lng


class UILanguageEnum(Enum):

    AUTO = ConfigItem(Lng.UI_K_71BBC726AC, 'auto')
    ZH = ConfigItem(Lng.UI_K_D688A3A4D0, 'zh')
    EN = ConfigItem('English', 'en')
    TH = ConfigItem('Thai', 'th')

class ThemeEnum(Enum):

    AUTO = ConfigItem(Lng.UI_K_71BBC726AC, 'Auto')
    LIGHT = ConfigItem(Lng.UI_K_48D0A09BDD, 'Light')
    DARK = ConfigItem(Lng.UI_K_41E8E8B993, 'Dark')



class BackgroundTypeEnum(Enum):

    VERSION_POSTER = ConfigItem(Lng.UI_VERSION_POSTER, 'version_poster')
    STATIC = ConfigItem(Lng.UI_STATIC_BACKGROUND, 'static_background')
    DYNAMIC = ConfigItem(Lng.UI_DYNAMIC_BACKGROUND, 'dynamic_background')
    NONE = ConfigItem(Lng.UI_K_D81BB206A8, 'none')


class CustomConfig(YamlConfig):

    def __init__(self):
        YamlConfig.__init__(self, module_name='custom')

    @property
    def ui_language(self) -> str:
        """
        UI language
        :return:
        """
        return self.get('ui_language', UILanguageEnum.AUTO.value.value)

    @ui_language.setter
    def ui_language(self, new_value: str) -> None:
        """
        UI language
        :return:
        """
        self.update('ui_language', new_value)

    @property
    def theme(self) -> str:
        """
        Theme
        :return:
        """
        return self.get('theme', ThemeEnum.AUTO.value.value)

    @theme.setter
    def theme(self, new_value: str) -> None:
        """
        Theme
        :return:
        """
        self.update('theme', new_value)

    @property
    def custom_banner(self) -> bool:
        """
        Custom homepage background
        :return:
        """
        return self.get('custom_banner', False)

    @custom_banner.setter
    def custom_banner(self, new_value: bool) -> None:
        """
        Custom homepage background
        :return:
        """
        self.update('custom_banner', new_value)

    @property
    def background_type(self) -> str:
        """
        Homepage background type (version poster / static background / dynamic background / none)
        """
        return self.get('background_type', BackgroundTypeEnum.STATIC.value.value)

    @background_type.setter
    def background_type(self, new_value: str) -> None:
        self.update('background_type', new_value)

    @property
    def last_version_poster_fetch_time(self) -> str:
        """
        Last fetch time of version poster
        """
        return self.get('last_version_poster_fetch_time', '')

    @last_version_poster_fetch_time.setter
    def last_version_poster_fetch_time(self, new_value: str) -> None:
        self.update('last_version_poster_fetch_time', new_value)

    @property
    def last_static_background_fetch_time(self) -> str:
        """
        Last fetch time of static background
        """
        return self.get('last_static_background_fetch_time', '')

    @last_static_background_fetch_time.setter
    def last_static_background_fetch_time(self, new_value: str) -> None:
        self.update('last_static_background_fetch_time', new_value)

    @property
    def last_dynamic_background_fetch_time(self) -> str:
        """
        Last fetch time of dynamic background
        """
        return self.get('last_dynamic_background_fetch_time', '')

    @last_dynamic_background_fetch_time.setter
    def last_dynamic_background_fetch_time(self, new_value: str) -> None:
        self.update('last_dynamic_background_fetch_time', new_value)

    @property
    def custom_theme_color(self) -> bool:
        """Whether to use custom theme color"""
        return self.get('custom_theme_color', False)

    @custom_theme_color.setter
    def custom_theme_color(self, value: bool) -> None:
        self.update('custom_theme_color', value)

    @property
    def theme_color_str(self) -> str:
        """
        Global theme color, format is "r,g,b"
        """
        return self.get('global_theme_color', '')

    @property
    def theme_color(self) -> tuple[int, int, int]:
        """
        (r, g, b)
        """
        color_str = self.theme_color_str
        if color_str:
            parts = [p.strip() for p in color_str.split(',')]
            if len(parts) == 3 and all(p.isdigit() for p in parts):
                r, g, b = map(int, parts)
                if all(0 <= c <= 255 for c in (r, g, b)):
                    return r, g, b

        # See code.
        return 0, 120, 215

    @theme_color.setter
    def theme_color(self, new_value: tuple) -> None:
        """
        (r, g, b)
        """
        color_str = f"{new_value[0]},{new_value[1]},{new_value[2]}"
        self.update('global_theme_color', color_str)

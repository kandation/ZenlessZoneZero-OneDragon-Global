from enum import Enum
from typing import Optional, Iterable, Any

from one_dragon.utils.i18_utils import gt


class ConfigItem:

    def __init__(self, label: str, value: Any = None, desc: Optional[str] = None):
        """
        :param label: 
        :param value:
        """
        self.label: str = label  # See code.
        self.value: Any = label if value is None else value  # See code.
        self.desc: str = desc if desc is not None else ''  # See code.

    @property
    def ui_text(self) -> str:
        """Displayed text"""
        return gt(self.label)

    @property
    def ui_desc(self) -> str:
        """Translated option description for UI."""
        return gt(self.desc) if self.desc else ''


def get_config_item_from_enum(enum: Iterable[Enum], value: Any) -> Optional[ConfigItem]:
    """
    :param enum: 
    :param value: 
    :return:
    """
    for item in enum:
        if not isinstance(item.value, ConfigItem):
            continue
        config_item: ConfigItem = item.value
        if config_item.value == value:
            return config_item
    return None

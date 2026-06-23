from abc import ABC, abstractmethod
from enum import Enum

from one_dragon.base.operation.application.application_const import DEFAULT_GROUP_ID


class SettingType(Enum):
    """Display mode of the settings interface."""

    INTERFACE = "interface"  # See code.
    FLYOUT = "flyout"  # See code.


class GroupIdMixin:
    """Provides a unified property for settings interfaces that require group_id."""

    group_id: str = DEFAULT_GROUP_ID


class AppSettingProvider(ABC):
    """
    Base class for application setting providers.

    Automatically discovered by file name convention (*_app_setting.py).
    Each file should contain exactly one AppSettingProvider subclass.

    Subclasses must declare:
        - ``app_id``: must match the APP_ID of the corresponding app
        - ``setting_type``: ``SettingType.INTERFACE`` or ``SettingType.FLYOUT``
        - ``get_setting_cls()``: lazily returns the settings interface class
    """

    app_id: str
    setting_type: SettingType

    @staticmethod
    @abstractmethod
    def get_setting_cls() -> type:
        """
        Returns the settings interface class (lazy import).

        - setting_type == SettingType.INTERFACE: returns a BaseInterface subclass
        - setting_type == SettingType.FLYOUT: returns an AppSettingFlyout subclass
        """
        ...

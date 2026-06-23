from __future__ import annotations

from enum import Enum
from typing import cast

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.config.yaml_config import YamlConfig
from one_dragon.utils.i18_utils import gt


class NotifyLevel:
    """Old version notification level, only used for migrating existing configurations."""

    OFF = 0
    APP = 1
    ALL = 2
    MERGE = 3


class NotifyLifecycleMode(Enum):
    """Application lifecycle notification mode."""

    OFF = ConfigItem(label=gt('Close'), value='off', desc='不发送开始和结束通知')
    FINISH_ONLY = ConfigItem(label=gt('On Completion Only'), value='finish_only', desc='应用完成后发送通知')
    START_AND_FINISH = ConfigItem(label=gt('Start and End'), value='start_and_finish', desc='应用开始和完成时发送通知')


class NotifyDetailMode(Enum):
    """Node detail notification mode."""

    OFF = ConfigItem(label=gt('Close'), value='off', desc='不发送节点细节通知')
    ERROR_ONLY = ConfigItem(label=gt('On Failure Only'), value='error_only', desc='只在节点失败时立即通知')
    ALL = ConfigItem(label=gt('One by one'), value='all', desc='每个标记节点完成后立即通知')
    MERGE = ConfigItem(label=gt('Merge'), value='merge', desc='应用结束时合并发送节点细节')


class NotifyConfig(YamlConfig):

    def __init__(self, instance_idx: int, app_map: dict[str, str]) -> None:
        YamlConfig.__init__(self, 'notify', instance_idx=instance_idx)
        self.app_map = app_map.copy()
        self._migrate_legacy_config()

    @property
    def title(self) -> str:
        return self.get('title', gt('One-click task notification'))

    @title.setter
    def title(self, new_value: str) -> None:
        self.update('title', new_value)

    @property
    def enable_notify(self) -> bool:
        return self.get('enable_notify', True)

    @enable_notify.setter
    def enable_notify(self, new_value: bool) -> None:
        self.update('enable_notify', new_value)

    @property
    def merge_error_immediate_notify(self) -> bool:
        return self.get('merge_error_immediate_notify', self.get('notify_on_error', True))

    @merge_error_immediate_notify.setter
    def merge_error_immediate_notify(self, new_value: bool) -> None:
        self.update('merge_error_immediate_notify', new_value)

    @property
    def application_notify_settings(self) -> dict[str, dict[str, str]]:
        value = self.get('applications', {})
        if not isinstance(value, dict):
            return {}
        return cast(dict[str, dict[str, str]], value)

    def get_app_notify_modes(self, app_id: str) -> tuple[str, str]:
        """
        Get the two-dimensional notification modes for the application.
        """
        app_setting = self.application_notify_settings.get(app_id)
        if isinstance(app_setting, dict):
            lifecycle = app_setting.get('lifecycle', NotifyLifecycleMode.START_AND_FINISH.value.value)
            detail = app_setting.get('detail', NotifyDetailMode.ALL.value.value)
            return lifecycle, detail

        return self._get_legacy_modes(app_id)

    def set_app_notify_modes(
        self,
        app_id: str,
        lifecycle: str | None = None,
        detail: str | None = None,
    ) -> None:
        """
        Set the two-dimensional notification modes for the application.
        """
        current_lifecycle, current_detail = self.get_app_notify_modes(app_id)
        next_lifecycle = current_lifecycle if lifecycle is None else lifecycle
        next_detail = current_detail if detail is None else detail

        settings: dict[str, dict[str, str]] = {}
        for setting_app_id, app_setting in self.application_notify_settings.items():
            if isinstance(setting_app_id, str) and isinstance(app_setting, dict):
                settings[setting_app_id] = app_setting.copy()
        settings[app_id] = {
            'lifecycle': next_lifecycle,
            'detail': next_detail,
        }
        self.update('applications', settings)

    def get_app_lifecycle_mode(self, app_id: str) -> str:
        """
        Get the application lifecycle notification mode.
        """
        lifecycle, _ = self.get_app_notify_modes(app_id)
        return lifecycle

    def set_app_lifecycle_mode(self, app_id: str, mode: str) -> None:
        """
        Set the application lifecycle notification mode.
        """
        self.set_app_notify_modes(app_id, lifecycle=mode)

    def get_app_detail_mode(self, app_id: str) -> str:
        """
        Get the node detail notification mode.
        """
        _, detail = self.get_app_notify_modes(app_id)
        return detail

    def set_app_detail_mode(self, app_id: str, mode: str) -> None:
        """
        Set the node detail notification mode.
        """
        self.set_app_notify_modes(app_id, detail=mode)

    # ----------  2027/1/1 ----------

    def _migrate_legacy_config(self) -> None:
        """
        Migrate the legacy notification configuration from the main branch to the two-dimensional configuration and persist it.
        """
        if isinstance(self.get('applications', None), dict):
            return

        setting: dict[str, dict[str, str]] = {}
        for app_id in self.app_map:
            lifecycle, detail = self._get_legacy_modes(app_id)
            setting[app_id] = {
                'lifecycle': lifecycle,
                'detail': detail,
            }

        self.update('applications', setting, save=False)
        self.update('merge_error_immediate_notify', self.get('notify_on_error', True), save=False)
        self.update('notify_schema_version', 2)

    def _get_legacy_modes(self, app_id: str) -> tuple[str, str]:
        """
        Get the new two-dimensional mode mapped from the legacy configuration.
        """
        level = int(self.get(app_id, NotifyLevel.ALL))
        return self._legacy_level_to_modes(level)

    def _legacy_level_to_modes(self, level: int) -> tuple[str, str]:
        """
        Convert the legacy notification level to the new two-dimensional mode.
        """
        if level <= NotifyLevel.OFF:
            return NotifyLifecycleMode.OFF.value.value, NotifyDetailMode.OFF.value.value
        lifecycle = (
            NotifyLifecycleMode.START_AND_FINISH.value.value
            if self.get('enable_before_notify', True)
            else NotifyLifecycleMode.FINISH_ONLY.value.value
        )
        if level == NotifyLevel.APP:
            detail = NotifyDetailMode.ERROR_ONLY.value.value if self.get('notify_on_error', True) else NotifyDetailMode.OFF.value.value
        elif level == NotifyLevel.MERGE:
            detail = NotifyDetailMode.MERGE.value.value
        else:
            detail = NotifyDetailMode.ALL.value.value
        return lifecycle, detail

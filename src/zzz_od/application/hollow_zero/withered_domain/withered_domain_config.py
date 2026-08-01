from enum import Enum

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.operation.application.application_config import ApplicationConfig
from one_dragon_qt.widgets.setting_card.yaml_config_adapter import YamlConfigAdapter
from zzz_od.application.hollow_zero.withered_domain import withered_domain_const
from one_dragon.i18n import Lng


class HollowZeroExtraTask(Enum):

    NONE = ConfigItem(Lng.UI_K_59DD0BA6B6)
    EVA_POINT = ConfigItem(Lng.UI_K_B92A4AE5B6)
    PERIOD_REWARD = ConfigItem(Lng.UI_K_EA3BEC89D5)


class HollowZeroExtraExitEnum(Enum):

    COMPLETE = ConfigItem(Lng.STATUS_K_7BEF77252D)
    LEVEL_2_EVA = ConfigItem(Lng.UI_K_470BCD19C6)
    LEVEL_3_EVA = ConfigItem(Lng.UI_K_5A56ACDBE5)


class WitheredDomainConfig(ApplicationConfig):

    def __init__(self, instance_idx: int, group_id: str):
        ApplicationConfig.__init__(
            self,
            app_id=withered_domain_const.APP_ID,
            instance_idx=instance_idx,
            group_id=group_id,
        )

    @property
    def mission_name(self) -> str:
        return self.get('mission_name', '旧都列车-内部')

    @mission_name.setter
    def mission_name(self, new_value: str):
        self.update('mission_name', new_value)

    @property
    def challenge_config(self) -> str:
        return self.get('challenge_config', '默认-专属空洞-艾莲')

    @challenge_config.setter
    def challenge_config(self, new_value: str):
        self.update('challenge_config', new_value)

    @property
    def challenge_config_adapter(self) -> YamlConfigAdapter:
        return YamlConfigAdapter(self, 'challenge_config', '默认-专属空洞-艾莲')

    @property
    def weekly_plan_times(self) -> int:
        return self.get('weekly_plan_times', 2)

    @weekly_plan_times.setter
    def weekly_plan_times(self, new_value: int):
        self.update('weekly_plan_times', new_value)

    @property
    def daily_plan_times(self) -> int:
        return self.get('daily_plan_times', 99)

    @daily_plan_times.setter
    def daily_plan_times(self, new_value: int):
        self.update('daily_plan_times', new_value)

    @property
    def extra_task(self) -> str:
        return self.get('extra_task', HollowZeroExtraTask.PERIOD_REWARD.value.value)

    @extra_task.setter
    def extra_task(self, new_value: str):
        self.update('extra_task', new_value)

    @property
    def extra_exit(self) -> str:
        return self.get('extra_exit', HollowZeroExtraExitEnum.COMPLETE.value.value)

    @extra_exit.setter
    def extra_exit(self, new_value: str):
        self.update('extra_exit', new_value)

from enum import Enum
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from zzz_od.context.zzz_context import ZContext

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.config.yaml_config import YamlConfig
from one_dragon.base.operation.application.application_config import ApplicationConfig
from zzz_od.application.charge_plan.charge_plan_config import ChargePlanItem
from zzz_od.application.notorious_hunt import notorious_hunt_const
from one_dragon.i18n import Lng


class NotoriousHuntLevelEnum(Enum):

    DEFAULT = ConfigItem(Lng.UI_K_43F149177A)
    LEVEL_65 = ConfigItem(Lng.UI_K_165FEE17E9)
    LEVEL_60 = ConfigItem(Lng.UI_K_5A8A9EC02C)
    LEVEL_50 = ConfigItem(Lng.UI_K_66C09C4C62)
    LEVEL_40 = ConfigItem(Lng.UI_K_C2C7C6F442)
    LEVEL_30 = ConfigItem(Lng.UI_K_09D285948C)


class NotoriousHuntBuffEnum(Enum):

    BUFF_1 = ConfigItem(Lng.UI_K_125D9C2FC8, 1)
    BUFF_2 = ConfigItem(Lng.UI_K_2A525CF066, 2)
    BUFF_3 = ConfigItem(Lng.UI_K_A884B733D9, 3)


class NotoriousHuntWeekdayEnum(Enum):

    MONDAY = ConfigItem(Lng.UI_K_1603B069C2, 1)
    TUESDAY = ConfigItem(Lng.UI_K_B5A6A07E48, 2)
    WEDNESDAY = ConfigItem(Lng.UI_K_E60725E762, 3)
    THURSDAY = ConfigItem(Lng.UI_K_170FC8E27C, 4)
    FRIDAY = ConfigItem(Lng.UI_K_EB79CEA638, 5)
    SATURDAY = ConfigItem(Lng.UI_K_2457513054, 6)
    SUNDAY = ConfigItem(Lng.UI_K_562D7476AB, 7)


class NotoriousHuntConfig(ApplicationConfig):

    def __init__(self, instance_idx: int, group_id: str):
        ApplicationConfig.__init__(
            self,
            app_id=notorious_hunt_const.APP_ID,
            instance_idx=instance_idx,
            group_id=group_id,
        )

        self.plan_list: list[ChargePlanItem] = []

        for plan_item in self.data.get('plan_list', []):
            self.plan_list.append(ChargePlanItem(**plan_item))

        # ，2026-09-21
        self._migrate_legacy_config()

    def _migrate_legacy_config(self) -> None:
        """Migrate legacy config, can be deleted after 2026-09-21."""
        migrated: bool = False
        for plan_item in self.plan_list:
            if plan_item.tab_name == '挑战' or (
                    plan_item.tab_name == '作战'
                    and plan_item.category_name == '恶名狩猎'
            ):
                plan_item.tab_name = '训练'
                migrated = True

        if migrated:
            self.save()

    @property
    def weekly_challenge_start_weekday(self) -> int:
        return self.get('weekly_challenge_start_weekday', 1)

    @weekly_challenge_start_weekday.setter
    def weekly_challenge_start_weekday(self, new_value: int) -> None:
        self.update('weekly_challenge_start_weekday', new_value)

    @property
    def loop(self) -> bool:
        return self.get('loop', True)

    @loop.setter
    def loop(self, new_value: bool) -> None:
        self.update('loop', new_value)

    def save(self) -> None:
        plan_list = []
        for plan_item in self.plan_list:
            plan_list.append({
                'tab_name': plan_item.tab_name,
                'category_name': plan_item.category_name,
                'mission_type_name': plan_item.mission_type_name,
                'mission_name': plan_item.mission_name,
                'level': plan_item.level,
                'predefined_team_idx': plan_item.predefined_team_idx,
                'auto_battle_config': plan_item.auto_battle_config,
                'run_times': plan_item.run_times,
                'plan_times': plan_item.plan_times,
                'notorious_hunt_buff_num': plan_item.notorious_hunt_buff_num,
                'plan_id': plan_item.plan_id,
            })
        self.data['plan_list'] = plan_list

        YamlConfig.save(self)

    def add_plan(self, plan: ChargePlanItem) -> None:
        self.plan_list.append(plan)
        self.save()

    def delete_plan(self, idx: int) -> None:
        if idx < 0 or idx >= len(self.plan_list):
            return
        self.plan_list.pop(idx)
        self.save()

    def update_plan(self, idx: int, plan: ChargePlanItem) -> None:
        if idx < 0 or idx >= len(self.plan_list):
            return
        self.plan_list[idx] = plan
        self.save()

    def move_top(self, idx: int) -> None:
        """Move to top"""
        if idx <= 0 or idx >= len(self.plan_list):
            return

        plan = self.plan_list.pop(idx)
        self.plan_list.insert(0, plan)
        self.save()

    def reset_plans(self) -> None:
        """Reset operation plans based on run count; only plans not skipped participate in judgment and deduction."""
        if len(self.plan_list) == 0:
            return

        eligible = [plan for plan in self.plan_list if not plan.skipped and plan.plan_times > 0]
        if len(eligible) == 0:
            return

        modified: bool = False
        while True:
            all_finish: bool = True
            for plan in eligible:
                if plan.run_times < plan.plan_times:
                    all_finish = False

            if not all_finish:
                break

            for plan in eligible:
                plan.run_times -= plan.plan_times

            modified = True

        if modified:
            self.save()

    def get_next_plan(self, last_tried_plan: ChargePlanItem | None = None) -> ChargePlanItem | None:
        """
        Get the next unfinished and not skipped plan.

        Args:
            last_tried_plan: The last tried plan. If None, search from the beginning of the list;
                otherwise search from after that plan, return None at the end (no wrap-around).
        """
        if len(self.plan_list) == 0:
            return None

        start_index = 0
        if last_tried_plan is not None:
            # ，
            last_tried_index = -1
            for i, plan in enumerate(self.plan_list):
                if self._is_same_plan(plan, last_tried_plan):
                    last_tried_index = i
                    break

            if last_tried_index != -1:
                start_index = last_tried_index + 1
                if start_index >= len(self.plan_list):
                    return None
            # start_index  0，

        for i in range(start_index, len(self.plan_list)):
            plan = self.plan_list[i]
            if plan.skipped:
                continue
            if plan.run_times < plan.plan_times:
                return plan

        return None

    def all_plan_finished(self) -> bool:
        """Whether all plans are completed (skip skipped plans)."""
        for plan in self.plan_list:
            if plan.skipped:
                continue
            if plan.run_times < plan.plan_times:
                return False
        return True

    def add_plan_run_times(self, to_add: ChargePlanItem) -> None:
        """
        Find a suitable plan and increase the run count by one
        """
        # See code.
        for plan in self.plan_list:
            if not self._is_same_plan(plan, to_add):
                continue
            if plan.run_times >= plan.plan_times:
                continue
            plan.run_times += 1
            self.save()
            return

        # See code.
        for plan in self.plan_list:
            if not self._is_same_plan(plan, to_add):
                continue
            plan.run_times += 1
            self.save()
            return

    def _is_same_plan(self, x: ChargePlanItem, y: ChargePlanItem) -> bool:
        if x is None or y is None:
            return False

        # plan_id ： mission_name  None，
        # See code.
        if x.plan_id and y.plan_id:
            return x.plan_id == y.plan_id

        # plan_id
        return (x.tab_name == y.tab_name
                and x.category_name == y.category_name
                and x.mission_type_name == y.mission_type_name
                and x.mission_name == y.mission_name)

    # 运行态/身份字段(set_config 拒绝;详见 spec v5 _RO_FIELDS)
    _RO_FIELDS: ClassVar[set[str]] = {'plan_id'}

    @classmethod
    def validate_item(cls, ctx: 'ZContext', item: ChargePlanItem) -> str | None:
        """校验 plan item 业务合法性:mission_type 在 compendium 合法(恶名狩猎域)。

        mission_name 常为 None(恶名狩猎按 plan_id 区分),不校验 mission 层级。
        合法返 None,非法返原因(含合法值)。
        """
        mission_types = [m.value for m in ctx.compendium_service.get_notorious_hunt_plan_mission_type_list(item.category_name)]
        if item.mission_type_name not in mission_types:
            return f'mission_type {item.mission_type_name} 不合法(合法: {mission_types})'
        return None

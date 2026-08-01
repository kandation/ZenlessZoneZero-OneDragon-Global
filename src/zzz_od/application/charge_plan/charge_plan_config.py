import uuid
from dataclasses import dataclass, field, fields
from enum import Enum

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.config.yaml_config import YamlConfig
from one_dragon.base.operation.application.application_config import ApplicationConfig
from zzz_od.application.charge_plan import charge_plan_const
from one_dragon.i18n import Lng


class CardNumEnum(Enum):
    DEFAULT = ConfigItem(Lng.UI_K_F80E7F371B)
    NUM_1 = ConfigItem(Lng.UI_K_FB321F7B22, '1')
    NUM_2 = ConfigItem(Lng.UI_K_4194133BA2, '2')
    NUM_3 = ConfigItem(Lng.UI_K_1FCBB1D60C, '3')
    NUM_4 = ConfigItem(Lng.UI_K_A31A617EE2, '4')
    NUM_5 = ConfigItem(Lng.UI_K_5001F374F3, '5')


class RestoreChargeEnum(Enum):
    NONE = ConfigItem(Lng.UI_K_57ED1190D3)
    BACKUP_ONLY = ConfigItem(Lng.UI_K_9B9AFC9DEE)
    ETHER_ONLY = ConfigItem(Lng.UI_K_D46C0510EF)
    BOTH = ConfigItem(Lng.UI_K_C946B97EE3)


@dataclass
class ChargePlanItem:
    tab_name: str = '训练'
    category_name: str = '实战模拟室'
    mission_type_name: str = '基础材料'
    mission_name: str | None = '调查专项'
    level: str = '默认等级'
    auto_battle_config: str = '全配队通用'
    run_times: int = 0
    plan_times: int = 1
    card_num: str = CardNumEnum.DEFAULT.value.value  # See code.
    predefined_team_idx: int = -1  # -1
    notorious_hunt_buff_num: int = 1  # buff
    plan_id: str | None = None  # See code.
    skipped: bool = field(default=False, repr=False, metadata={'persist': False})  # See code.

    def __post_init__(self) -> None:
        if self.plan_id is None:
            self.plan_id = str(uuid.uuid4())

    @property
    def is_agent_plan(self) -> bool:
        return self.mission_type_name == '代理人方案培养'

    @property
    def uid(self) -> str:
        tab_name = self.tab_name or ''
        category_name = self.category_name or ''
        mission_type_name = self.mission_type_name or ''
        mission_name = self.mission_name or ''
        return f'{tab_name}_{category_name}_{mission_type_name}_{mission_name}'

    @property
    def estimated_charge_power(self) -> int:
        # ；
        if self.category_name == '实战模拟室':
            if self.card_num == CardNumEnum.DEFAULT.value.value:
                return 20
            return int(self.card_num) * 20
        if self.category_name == '区域巡防':
            return 60
        if self.category_name == '专业挑战室':
            return 40
        if self.category_name == '恶名狩猎':
            return 60
        return 0  # ，

    def to_dict(self, *, include_plan_id: bool = True) -> dict[str, str | int | None]:
        return {
            item.name: getattr(self, item.name)
            for item in fields(self)
            if item.metadata.get('persist', True)
            and (include_plan_id or item.name != 'plan_id')
        }

    def to_history_dict(self) -> dict[str, str | int | None]:
        return self.to_dict(include_plan_id=False)

    @classmethod
    def from_dict(cls, data: dict) -> 'ChargePlanItem':
        return cls(**data)


class ChargePlanConfig(ApplicationConfig):

    def __init__(self, instance_idx: int, group_id: str):
        ApplicationConfig.__init__(
            self,
            instance_idx=instance_idx,
            group_id=group_id,
            app_id=charge_plan_const.APP_ID,
        )

        self.plan_list: list[ChargePlanItem] = []

        for plan_item in self.data.get('plan_list', []):
            self.plan_list.append(ChargePlanItem(**plan_item))

    def save(self):
        plan_list = []

        new_history_list = []

        for plan_item in self.plan_list:
            plan_data = plan_item.to_dict()
            history_data = plan_item.to_history_dict()

            new_history_list.append(history_data)
            plan_list.append(plan_data)

        old_history_list = self.history_list
        for old_history_data in old_history_list:
            old_history = ChargePlanItem(**old_history_data)
            with_new = False
            for plan in self.plan_list:
                if self._is_same_plan(plan, old_history, compare_plan_id=False):
                    with_new = True
                    break

            if not with_new:
                new_history_list.append(old_history.to_history_dict())

        self.data['plan_list'] = plan_list
        self.data['history_list'] = new_history_list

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

    def move_up(self, idx: int) -> None:
        if idx <= 0 or idx >= len(self.plan_list):
            return

        tmp = self.plan_list[idx - 1]
        self.plan_list[idx - 1] = self.plan_list[idx]
        self.plan_list[idx] = tmp

        self.save()

    def move_top(self, idx: int) -> None:
        if idx <= 0 or idx >= len(self.plan_list):
            return

        tmp = self.plan_list[idx]
        self.plan_list.pop(idx)
        self.plan_list.insert(0, tmp)

        self.save()

    def reset_plans(self) -> None:
        """
        Reset the execution plan based on the number of runs (skip skipped plans).
        """
        if len(self.plan_list) == 0:
            return

        eligible = [p for p in self.plan_list if not p.skipped and p.plan_times > 0]
        if not eligible:
            return

        while True:
            if any(p.run_times < p.plan_times for p in eligible):
                break

            for plan in eligible:
                plan.run_times -= plan.plan_times

            self.save()

    def try_reset_plan_times_by_dt(self, current_dt: str) -> bool:
        """
        Args:
            current_dt: 

        Returns:
        """
        if not self.daily_reset_plan_times:
            return False
        if self.last_daily_reset_dt == current_dt:
            return False

        for plan in self.plan_list:
            plan.run_times = 0
        self.update('last_daily_reset_dt', current_dt, save=False)
        self.save()
        return True

    def get_next_plan(
        self, last_tried_plan: ChargePlanItem | None = None
    ) -> ChargePlanItem | None:
        """
        Get the next unfinished plan task (skip skipped plans).
        If last_tried_plan is provided, start searching after that task.
        If not provided, start searching from the beginning of the list for the first unfinished task.
        Args:
            last_tried_plan: The last plan that was tried.
        """
        if len(self.plan_list) == 0:
            return None

        start_index = 0
        if last_tried_plan is not None:
            # 1.
            last_tried_index = -1
            for i, plan in enumerate(self.plan_list):
                if self._is_same_plan(plan, last_tried_plan):
                    last_tried_index = i
                    break

            if last_tried_index != -1:
                start_index = last_tried_index + 1
                # ， None
                if start_index >= len(self.plan_list):
                    return None
            else:
                # 2.
                start_index = 0

        # 3.
        for i in range(start_index, len(self.plan_list)):
            plan = self.plan_list[i]
            if plan.skipped:
                continue
            if plan.run_times < plan.plan_times:
                return plan

        # 4.
        return None

    def all_plan_finished(self) -> bool:
        """
        Whether all plans are finished (skip skipped plans).
        """
        if self.plan_list is None:
            return True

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

    def _is_same_plan(
        self, x: ChargePlanItem, y: ChargePlanItem, compare_plan_id: bool = True
    ) -> bool:
        if x is None or y is None:
            return False

        # ID，ID
        if compare_plan_id and x.plan_id and y.plan_id:
            return x.plan_id == y.plan_id

        return x == y

    @property
    def history_list(self) -> list[dict]:
        return self.get('history_list', [])

    def get_history_by_uid(self, plan: ChargePlanItem) -> ChargePlanItem | None:
        history_list = self.history_list
        for history_data in history_list:
            history = ChargePlanItem(**history_data)
            if self._is_same_plan(history, plan, compare_plan_id=False):
                return history

    @property
    def loop(self) -> bool:
        return self.get('loop', True)

    @loop.setter
    def loop(self, new_value: bool) -> None:
        self.update('loop', new_value)

    @property
    def daily_reset_plan_times(self) -> bool:
        return self.get('daily_reset_plan_times', False)

    @daily_reset_plan_times.setter
    def daily_reset_plan_times(self, new_value: bool) -> None:
        self.update('daily_reset_plan_times', new_value)

    @property
    def last_daily_reset_dt(self) -> str:
        return self.get('last_daily_reset_dt', '')

    @last_daily_reset_dt.setter
    def last_daily_reset_dt(self, new_value: str) -> None:
        self.update('last_daily_reset_dt', new_value)

    @property
    def skip_plan(self) -> bool:
        return self.get('skip_plan', False)

    @skip_plan.setter
    def skip_plan(self, new_value: bool) -> None:
        self.update('skip_plan', new_value)

    @property
    def double_reward(self) -> bool:
        return self.get('double_reward', False)

    @double_reward.setter
    def double_reward(self, new_value: bool) -> None:
        self.update('double_reward', new_value)

    @property
    def combat_simulation_double_reward_config(self) -> ChargePlanItem:
        data = self.get('combat_simulation_double_reward_config', {})
        return ChargePlanItem.from_dict(data)

    @combat_simulation_double_reward_config.setter
    def combat_simulation_double_reward_config(self, new_value: ChargePlanItem) -> None:
        self.update('combat_simulation_double_reward_config', new_value.to_dict())

    @property
    def restore_charge(self) -> str:
        return self.get('restore_charge', RestoreChargeEnum.NONE.value.value)

    @restore_charge.setter
    def restore_charge(self, new_value: str) -> None:
        self.update('restore_charge', new_value)

    @property
    def is_restore_charge_enabled(self) -> bool:
        return self.restore_charge != RestoreChargeEnum.NONE.value.value

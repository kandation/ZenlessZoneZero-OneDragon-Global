import time
from typing import ClassVar

from one_dragon.base.geometry.point import Point
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation import Operation
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import NotifyTiming, node_notify
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import cv2_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from zzz_od.application.charge_plan import charge_plan_const
from zzz_od.application.charge_plan.charge_plan_config import (
    ChargePlanConfig,
    ChargePlanItem,
)
from zzz_od.application.notorious_hunt import notorious_hunt_const
from zzz_od.application.notorious_hunt.notorious_hunt_config import (
    NotoriousHuntConfig,
    NotoriousHuntLevelEnum,
)
from zzz_od.application.notorious_hunt.notorious_hunt_run_record import (
    NotoriousHuntRunRecord,
)
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.challenge_mission.check_next_after_battle import (
    ChooseNextOrFinishAfterBattle,
)
from zzz_od.operation.challenge_mission.exit_in_battle import ExitInBattle
from zzz_od.operation.choose_predefined_team import ChoosePredefinedTeam
from zzz_od.operation.compendium.notorious_hunt_move import NotoriousHuntMove
from zzz_od.operation.restore_charge import RestoreCharge
from zzz_od.operation.zzz_operation import ZOperation
from zzz_od.screen_area.screen_normal_world import ScreenNormalWorldEnum
from one_dragon.i18n import Lng


class NotoriousHunt(ZOperation):

    STATUS_WITH_LEFT_TIMES: ClassVar[str] = '周期挑战有剩余次数'
    STATUS_NO_LEFT_TIMES: ClassVar[str] = '周期挑战无剩余次数'
    STATUS_BLOCKED_BY_LEFT_TIMES: ClassVar[str] = '周期挑战有剩余次数，本次跳过深度追猎'
    STATUS_CHARGE_NOT_ENOUGH: ClassVar[str] = '电量不足'
    STATUS_FIGHT_TIMEOUT: ClassVar[str] = '战斗超时'

    def __init__(self, ctx: ZContext, plan: ChargePlanItem,
                 use_charge_power: bool = False):
        """
        :param ctx:
        """
        ZOperation.__init__(
            self, ctx,
            op_name='{} {}'.format(
                gt(Lng.OP_K_2EA890D436, 'game'),
                gt(plan.mission_type_name, 'game')
            )
        )
        self.charge_plan_config: ChargePlanConfig = self.ctx.run_context.get_config(
            app_id=charge_plan_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        self.config: NotoriousHuntConfig = self.ctx.run_context.get_config(
            app_id=notorious_hunt_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        self.run_record: NotoriousHuntRunRecord = self.ctx.run_context.get_run_record(
            app_id=notorious_hunt_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
        )

        self.plan: ChargePlanItem = plan
        self.use_charge_power: bool = use_charge_power  # See code.
        self.can_run_times: int = -1

    def _match_mission_type(self, target_name: str, ocr_result: str) -> bool:
        """
        Match mission type name (supports bidirectional alias lookup).
        """
        names = [target_name]
        hunt_category = self.ctx.compendium_service.get_category_data('训练', '恶名狩猎')
        if hunt_category:
            for mt in hunt_category.mission_type_list:
                if mt.mission_type_name == target_name or target_name in mt.alias_list:
                    names.append(mt.mission_type_name)
                    names.extend(mt.alias_list)
                    names = list(set(names))
                    break
        return any(str_utils.find_by_lcs(gt(n, 'game'), ocr_result, percent=0.5) for n in names)

    @operation_node(Lng.OP_K_B2C8FAD7A3, node_max_retry_times=60)
    def wait_entry_load(self) -> OperationRoundResult:
        r1 = self.round_by_find_area(self.last_screenshot, '恶名狩猎', '当期剩余奖励次数')
        if r1.is_success:
            return self.round_success(r1.status, wait=1)  # See code.

        r2 = self.round_by_find_area(self.last_screenshot, '恶名狩猎', '按钮-街区')
        if r2.is_success:
            return self.round_success(r2.status, wait=1)  # See code.

        return self.round_retry(r1.status, wait=1)

    @node_from(from_name=Lng.OP_K_B2C8FAD7A3, status=Lng.STATUS_K_894971F840)
    @operation_node(Lng.OP_K_0054F6A48A)
    def check_mission(self) -> OperationRoundResult:
        if self.plan.is_agent_plan:
        # See code.
            return self.round_success()
        area = self.ctx.screen_loader.get_area('恶名狩猎', '标题-副本名称')
        ocr_result_map = self.ctx.ocr.crop_and_run_ocr(self.last_screenshot, area.rect)
        is_target_mission: bool = False  # See code.

        for ocr_result in ocr_result_map:
            if self._match_mission_type(self.plan.mission_type_name, ocr_result):
                is_target_mission = True
                break

        if is_target_mission:
            return self.round_success()
        else:
            return self.round_by_click_area('菜单', '返回', success_wait=1)

    @node_from(from_name=Lng.OP_K_B2C8FAD7A3, status=Lng.STATUS_K_53F49D9A4D)  # See code.
    @node_from(from_name=Lng.OP_K_0054F6A48A, status=Lng.UI_K_5F411223CA)  # See code.
    @operation_node(Lng.OP_K_98C426B4C2)
    def choose_mission(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('恶名狩猎', '副本名称列表')

        ocr_result_map = self.ctx.ocr.crop_and_run_ocr(self.last_screenshot, area.rect)

        for ocr_result, mrl in ocr_result_map.items():
            if self._match_mission_type(self.plan.mission_type_name, ocr_result):
                to_click = mrl.max.center + area.left_top + Point(0, 100)
                if self.ctx.controller.click(to_click):
                    return self.round_success(wait=2)

        # See code.
        hunt_category = self.ctx.compendium_service.get_category_data('训练', '恶名狩猎')
        with_left: bool = False  # See code.
        for mission_type in reversed(hunt_category.mission_type_list):
            if self._match_mission_type(self.plan.mission_type_name, mission_type.mission_type_name):
                break

            find: bool = False  # mission_type
            for ocr_result, _ in ocr_result_map.items():
                if str_utils.find_by_lcs(gt(mission_type.mission_type_name, 'game'), ocr_result, percent=0.5):
                    find = True
                    break

            if find:
                with_left = True

        drag_from = area.center
        if with_left:
            drag_to = Point(drag_from.x - 500, drag_from.y)
        else:
            drag_to = Point(drag_from.x + 500, drag_from.y)
        self.ctx.controller.drag_to(start=drag_from, end=drag_to)

        return self.round_retry(f'未能识别{self.plan.mission_type_name}', wait_round_time=2)

    @node_from(from_name=Lng.OP_K_0054F6A48A)  # See code.
    @node_from(from_name=Lng.OP_K_98C426B4C2)
    @operation_node(Lng.OP_K_89D65214BC, node_max_retry_times=10)
    def decide_notorious_hunt(self) -> OperationRoundResult:
        """
        Notorious Hunt Cycle Challenge

        When 'Deep Hunt - Info' appears, it means the cycle challenge's 'remaining attempts' are exhausted, so directly mark as complete.
        Determine the runnable count by recognizing the remaining reward attempts. Cycle challenge does not consume stamina.
        """

        if self.use_charge_power:
            return self.round_success('深度追猎')

        result = self.round_by_find_area(self.last_screenshot, '恶名狩猎', '深度追猎-信息')
        if result.is_success:
            self.run_record.left_times = 0
            return self.round_success(NotoriousHunt.STATUS_NO_LEFT_TIMES)
        else:
            area = self.ctx.screen_loader.get_area('恶名狩猎', '剩余次数')
            part = cv2_utils.crop_image_only(self.last_screenshot, area.rect)

            ocr_result = self.ctx.ocr.run_ocr_single_line(part)
            left_times = str_utils.get_positive_digits(ocr_result, None)
            if left_times is None:  # See code.
                if self.node_retry_times < self.node_max_retry_times:
                    return self.round_retry('未识别到剩余次数', wait=0.5)
                self.can_run_times = self.run_record.left_times
            else:
                self.run_record.left_times = left_times
                self.can_run_times = left_times

            log.info(*log_nt('Notorious hunt remaining rewards %(p0)s', p0=self.can_run_times))

            # See code.
            need_run_times = self.plan.plan_times - self.plan.run_times
            if self.can_run_times > need_run_times:
                self.can_run_times = need_run_times

            return self.round_success(NotoriousHunt.STATUS_WITH_LEFT_TIMES)

    @node_from(from_name=Lng.OP_K_89D65214BC, status=Lng.STATUS_K_DBB5ED0FC3)
    @operation_node(Lng.OP_K_85C02FFA2C)
    def decide_by_use_power(self) -> OperationRoundResult:
        """
        Notorious Hunt Deep Hunt

        It can officially start only when 'Deep Hunt - Info' appears and 'Deep Hunt - ON' is lit.
        The corresponding text for the area changes from "Remaining reward attempts" to "Power consumption". Deep Hunt consumes stamina.
        """

        # "-ON"
        result = self.round_by_find_and_click_area(self.last_screenshot, '恶名狩猎', '按钮-深度追猎-确认')
        if result.is_success:
            return self.round_wait(result.status, wait=1)
        result = self.round_by_find_area(self.last_screenshot, '恶名狩猎', '深度追猎-信息')
        if result.is_success:
            result = self.round_by_find_area(self.last_screenshot, '恶名狩猎', '按钮-深度追猎-ON')
            if result.is_success:
                return self.round_success(NotoriousHunt.STATUS_NO_LEFT_TIMES)
            result = self.round_by_find_area(self.last_screenshot, '恶名狩猎', '按钮-无报酬模式')
            if result.is_success:
                self.round_by_click_area('恶名狩猎', '按钮-深度追猎-ON')
                return self.round_wait(wait=1)
            return self.round_retry(wait=1)

        return self.round_success(NotoriousHunt.STATUS_BLOCKED_BY_LEFT_TIMES)

    @node_from(from_name=Lng.OP_K_89D65214BC, status=STATUS_WITH_LEFT_TIMES)
    @node_from(from_name=Lng.OP_K_85C02FFA2C, status=STATUS_NO_LEFT_TIMES)
    @operation_node(Lng.OP_K_E08B312EDB)
    def choose_level(self) -> OperationRoundResult:
        if self.plan.level == NotoriousHuntLevelEnum.DEFAULT.value.value:
            return self.round_success()

        self.round_by_click_area('恶名狩猎', '难度选择入口')
        time.sleep(1)

        screen = self.screenshot()
        area = self.ctx.screen_loader.get_area('恶名狩猎', '难度选择区域')
        result = self.round_by_ocr_and_click(screen, self.plan.level, area=area,
                                           success_wait=1)

        # See code.
        screen = self.screenshot()
        self.round_by_ocr_and_click(screen, self.plan.level, area=area,
                                    success_wait=1)

        if result.is_success:
            return result
        else:
            return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_E08B312EDB)
    @node_from(from_name=Lng.OP_K_AE21163420, status=RestoreCharge.STATUS_RESTORE_SUCCESS)
    @operation_node(Lng.UI_K_38CE27D846, node_max_retry_times=10)  # See code.
    def click_next(self) -> OperationRoundResult:
        # See code.
        result = self.round_by_find_area(self.last_screenshot, '恢复电量', '标题-恢复电量')
        if result.is_success:
            return self.round_success(status=NotoriousHunt.STATUS_CHARGE_NOT_ENOUGH)

        # See code.
        result = self.round_by_find_area(self.last_screenshot, '实战模拟室', '出战')
        if result.is_success:
            return self.round_success(result.status)

        result = self.round_by_find_and_click_area(self.last_screenshot, '实战模拟室', '下一步')
        if result.is_success:
            time.sleep(0.5)
            self.ctx.controller.mouse_move(ScreenNormalWorldEnum.UID.value.center)  # See code.
            return self.round_wait(result.status, wait=0.5)

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.UI_K_38CE27D846, status=STATUS_CHARGE_NOT_ENOUGH)
    @operation_node(Lng.OP_K_AE21163420)
    def restore_charge(self) -> OperationRoundResult:
        if not self.charge_plan_config.is_restore_charge_enabled:
            return self.round_success(NotoriousHunt.STATUS_CHARGE_NOT_ENOUGH)
        op = RestoreCharge(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.UI_K_38CE27D846, status=Lng.OP_K_8CBF72FF61)
    @operation_node(Lng.OP_SELECT_PREDEFINED_TEAM)
    def choose_predefined_team(self) -> OperationRoundResult:
        if self.plan.predefined_team_idx == -1:
            return self.round_success('无需选择预备编队')
        else:
            op = ChoosePredefinedTeam(self.ctx, [self.plan.predefined_team_idx])
            return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_SELECT_PREDEFINED_TEAM)
    @operation_node(Lng.OP_K_8CBF72FF61)
    def click_start(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(
            self.last_screenshot, '实战模拟室', '出战',
            success_wait=1, retry_wait_round=1
        )

    @node_from(from_name=Lng.OP_K_8CBF72FF61)
    @node_from(from_name=Lng.OP_K_C4C9C30D71)
    @operation_node(Lng.OP_K_F7FF5E031D)
    def init_auto_battle(self) -> OperationRoundResult:
        if self.plan.predefined_team_idx == -1:
            auto_battle = self.plan.auto_battle_config
        else:
            team_list = self.ctx.team_config.team_list
            auto_battle = team_list[self.plan.predefined_team_idx].auto_battle

        self.ctx.auto_battle_context.init_auto_op(
            sub_dir='auto_battle',
            op_name=auto_battle,
        )
        return self.round_success()

    @node_from(from_name=Lng.OP_K_F7FF5E031D)
    @operation_node(Lng.OP_K_5833503D4F, node_max_retry_times=60, is_start_node=False)
    def wait_battle_screen(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-普通攻击')
        if result.is_success:
            return self.round_success(self.plan.mission_type_name)

        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-交互')
        if result.is_success:
            return self.round_success(self.plan.mission_type_name)

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_5833503D4F)
    @operation_node(Lng.OP_K_8407102286)
    def run_battle(self) -> OperationRoundResult:
        op = NotoriousHuntMove(self.ctx, self.plan.notorious_hunt_buff_num)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_8407102286)
    @node_from(from_name=Lng.STATUS_K_2EE62EECCC, status=Lng.STATUS_K_B8269061B0)
    @operation_node(Lng.OP_K_B904AB875C)
    def start_auto_op(self) -> OperationRoundResult:
        self.ctx.auto_battle_context.start_auto_battle()
        return self.round_success()

    @node_from(from_name=Lng.OP_K_B904AB875C)
    @operation_node(Lng.UI_AUTO_BATTLE, mute=True, timeout_seconds=600)
    def auto_battle(self) -> OperationRoundResult:
        if self.ctx.auto_battle_context.last_check_end_result is not None:
            self.ctx.auto_battle_context.stop_auto_battle()
            return self.round_success(status=self.ctx.auto_battle_context.last_check_end_result)

        self.ctx.auto_battle_context.check_battle_state(
            self.last_screenshot, self.last_screenshot_time,
            check_battle_end_normal_result=True,
        )

        return self.round_wait(wait=self.ctx.battle_assistant_config.screenshot_interval)

    @node_from(from_name=Lng.UI_AUTO_BATTLE, status=Lng.STATUS_K_11F77CC205)
    @operation_node(Lng.STATUS_K_2EE62EECCC)
    def battle_fail(self) -> OperationRoundResult:
        result = self.round_by_find_and_click_area(self.last_screenshot, '战斗画面', '战斗结果-倒带')

        if result.is_success:
            self.ctx.auto_battle_context.last_check_end_result = None
            return self.round_success(result.status, wait=1)

        result = self.round_by_find_and_click_area(self.last_screenshot, '战斗画面', '战斗结果-撤退')
        if result.is_success:
            return self.round_success(result.status, wait=1)

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.STATUS_K_2EE62EECCC, status=Lng.STATUS_K_8615CE5221)
    @operation_node(Lng.OP_K_682CB71CFE)
    def battle_fail_exit(self) -> OperationRoundResult:
        result = self.round_by_find_and_click_area(self.last_screenshot, '战斗画面', '战斗结果-退出')

        if result.is_success:  # See code.
            return self.round_fail(result.status, wait=10)
        else:
            return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_8407102286, success=False)
    @node_from(from_name=Lng.UI_AUTO_BATTLE, success=False, status=Operation.STATUS_TIMEOUT)
    @operation_node(Lng.OP_K_795268FEF7)
    def exit_battle(self) -> OperationRoundResult:
        self.ctx.auto_battle_context.stop_auto_battle()
        op = ExitInBattle(self.ctx, '战斗-挑战结果-失败', '按钮-退出')
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_795268FEF7)
    @operation_node(Lng.OP_K_8E72DAD929)
    def click_result_exit(self) -> OperationRoundResult:
        result = self.round_by_find_and_click_area(screen_name='战斗-挑战结果-失败', area_name='按钮-退出',
                                                   until_not_find_all=[('战斗-挑战结果-失败', '按钮-退出')],
                                                   success_wait=1, retry_wait=1)
        if result.is_success:
            return self.round_fail(status=NotoriousHunt.STATUS_FIGHT_TIMEOUT)
        else:
            return self.round_retry(status=result.status, wait=1)

    @node_from(from_name=Lng.UI_AUTO_BATTLE)
    @node_notify(when=NotifyTiming.CURRENT_SUCCESS, detail=True)
    @operation_node(Lng.OP_K_9B6370E626)
    def after_battle(self) -> OperationRoundResult:
        self.can_run_times -= 1
        if self.use_charge_power:
            self.charge_plan_config.add_plan_run_times(self.plan)
        else:
            self.run_record.left_times = self.run_record.left_times - 1
            self.config.add_plan_run_times(self.plan)
        return self.round_success()

    @node_from(from_name=Lng.OP_K_9B6370E626)
    @operation_node(Lng.OP_K_457B2AECEC)
    def check_next(self) -> OperationRoundResult:
        if self.use_charge_power:
            try_next = self.plan.plan_times > self.plan.run_times
        else:
            try_next = self.can_run_times > 0
        op = ChooseNextOrFinishAfterBattle(self.ctx, try_next, is_agent_plan=self.plan.is_agent_plan)
        result = op.execute()
        if result.status == '战斗结果-完成' and self.can_run_times > 0:
            # See code.
            self.run_record.left_times = 0
        return self.round_by_op_result(result)

    @node_from(from_name=Lng.OP_K_457B2AECEC, status=Lng.STATUS_K_38FB26B404)
    @operation_node(Lng.OP_K_C4C9C30D71)
    def restart_confirm(self) -> OperationRoundResult:
        if self.use_charge_power:  # See code.
            return self.round_success()
        return self.round_by_find_and_click_area(self.last_screenshot, '恶名狩猎', '重新开始-确认',
                                                 success_wait=1, retry_wait_round=1)

    @node_from(from_name=Lng.OP_K_457B2AECEC, status=Lng.STATUS_K_5D354BA5B2)
    @operation_node(Lng.OP_K_42A7FF4606, node_max_retry_times=60)
    def wait_back_to_entry(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '恶名狩猎', '剩余奖励次数')
        if result.is_success:  # See code.
            return self.round_success(wait=1)

        result = self.round_by_find_area(self.last_screenshot, '恶名狩猎', '按钮-街区')
        if result.is_success:  # See code.
            return self.round_success(wait=1)

        return self.round_retry(result.status, wait=1)

    def handle_pause(self, e=None):
        self.ctx.auto_battle_context.stop_auto_battle()

    def handle_resume(self, e=None):
        if self.current_node.node is not None and self.current_node.node.cn == '自动战斗':
            self.ctx.auto_battle_context.resume_auto_battle()


def __debug_charge():
    """Test remaining attempts recognition."""
    ctx = ZContext()
    ctx.init()
    from one_dragon.utils import debug_utils
    screen = debug_utils.get_debug_image('_1774444468708')
    area = ctx.screen_loader.get_area('恶名狩猎', '剩余次数')
    part = cv2_utils.crop_image_only(screen, area.rect)
    ocr_result = ctx.ocr.run_ocr_single_line(part)
    left_times = str_utils.get_positive_digits(ocr_result, None)
    print(left_times)


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.run_context.start_running()
    op = NotoriousHunt(
        ctx,
        ChargePlanItem(
            category_name='恶名狩猎',
            mission_type_name='猎血清道夫',
            level=NotoriousHuntLevelEnum.DEFAULT.value.value,
            auto_battle_config='全配队通用',
            predefined_team_idx=-1,
        ),
        use_charge_power=False,
    )
    op.execute()


if __name__ == '__main__':
    __debug()

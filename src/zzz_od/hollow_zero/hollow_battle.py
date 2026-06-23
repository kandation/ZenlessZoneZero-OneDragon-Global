import time
from typing import Optional, ClassVar

from cv2.typing import MatLike

from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.operation.operation import Operation
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from zzz_od.application.hollow_zero.withered_domain import withered_domain_const
from zzz_od.application.hollow_zero.withered_domain.withered_domain_run_record import WitheredDomainRunRecord
from zzz_od.context.zzz_context import ZContext
from zzz_od.hollow_zero.game_data.hollow_zero_event import HollowZeroSpecialEvent
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class HollowBattle(ZOperation):

    STATUS_NEED_SPECIAL_MOVE: ClassVar[str] = '需要移动'
    STATUS_NO_NEED_SPECIAL_MOVE: ClassVar[str] = '不需要移动'
    STATUS_FAIL_TO_MOVE: ClassVar[str] = '移动失败'

    def __init__(self, ctx: ZContext, is_critical_stage: bool = False):
        """
        Called after confirming entry into battle
        Clicking the button after battle to exit is handled by the outer layer
        :param ctx:
        """
        event_name = HollowZeroSpecialEvent.IN_BATTLE.value.event_name
        ZOperation.__init__(
            self, ctx,
            op_name=gt(event_name, 'game')
        )

        self.run_record: Optional[WitheredDomainRunRecord] = self.ctx.run_context.get_run_record(
            instance_idx=self.ctx.current_instance_idx,
            app_id=withered_domain_const.APP_ID,
        )

        self.is_critical_stage: bool = is_critical_stage  # See code.
        self.move_times: int = 0  # See code.
        self.turn_times: int = 0  # See code.
        self.last_distance: Optional[float] = None  # See code.
        self.last_stuck_distance: Optional[float] = None  # See code.
        self.stuck_move_direction: int = 0  # See code.
        self.last_distance_to_turn: Optional[float] = None  # See code.

    def handle_init(self):
        self.distance_pos: Optional[Rect] = None  # See code.

    @operation_node(Lng.OP_K_F7FF5E031D, is_start_node=True)
    def load_auto_op(self) -> OperationRoundResult:
        self.ctx.auto_battle_context.init_auto_op(
            sub_dir='auto_battle',
            op_name=self.ctx.withered_domain.challenge_config.auto_battle,
        )
        return self.round_success()

    @node_from(from_name=Lng.OP_K_F7FF5E031D)
    @operation_node(Lng.OP_K_5833503D4F, node_max_retry_times=60)
    def wait_battle_screen(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-普通攻击', retry_wait_round=1)
        return result

    @node_from(from_name=Lng.OP_K_5833503D4F)
    @operation_node(Lng.OP_K_AFC09C80C9)
    def check_special_move(self):
        self.check_distance_to_move(self.last_screenshot)

        if self.ctx.auto_battle_context.with_distance_times >= 10:
            return self.round_success(HollowBattle.STATUS_NEED_SPECIAL_MOVE)
        if self.ctx.auto_battle_context.without_distance_times >= 10:
            self.ctx.auto_battle_context.start_auto_battle()
            return self.round_success(HollowBattle.STATUS_NO_NEED_SPECIAL_MOVE)

        return self.round_wait()

    @node_from(from_name=Lng.OP_K_AFC09C80C9, status=STATUS_NEED_SPECIAL_MOVE)
    @operation_node(Lng.OP_K_4DCD3EB2F7)
    def special_move(self):
        if (self.ctx.withered_domain.level_info.is_mission_type('旧都列车', 2)
            and self.ctx.withered_domain.level_info.level == 2):
            self.ctx.controller.move_w(press=True, press_time=1.5)
        else:
            self.ctx.controller.move_w(press=True, press_time=1.5)

        return self.round_success()

    @node_from(from_name=Lng.OP_K_4DCD3EB2F7)
    @node_from(from_name=Lng.UI_AUTO_BATTLE, status=STATUS_NEED_SPECIAL_MOVE)
    @operation_node(Lng.OP_K_9B813E3119)
    def move_to_battle(self) -> OperationRoundResult:
        self.check_distance_to_move(self.last_screenshot)

        if self.distance_pos is None:
            if self.ctx.auto_battle_context.without_distance_times >= 10:
                self.ctx.auto_battle_context.start_auto_battle()
                return self.round_success()
            else:
                return self.round_wait(wait=0.02)

        if self.move_times >= 20 or self.turn_times >= 60:
            # See code.
            return self.round_fail(HollowBattle.STATUS_FAIL_TO_MOVE)

        current_distance = self.ctx.auto_battle_context.last_check_distance
        if self.last_distance is not None and abs(self.last_distance - current_distance) < 0.5:
            log.info(*log_nt('Distance unchanged since last move, trying to escape'))
            if self.last_stuck_distance is not None and abs(self.last_stuck_distance - current_distance) < 0.5:
                # See code.
                log.info(*log_nt('Distance unchanged since last escape, change escape direction'))
                self.stuck_move_direction += 1
                if self.stuck_move_direction >= 6:
                    self.stuck_move_direction = 0

            self.last_distance = current_distance
            self.last_stuck_distance = current_distance

            self._get_rid_of_stuck()

            return self.round_wait(wait=0.5)

        pos = self.distance_pos.center
        if pos.x < 900:
            self.ctx.controller.turn_by_distance(-50)
            self.turn_times += 1
            return self.round_wait(wait=0.5)
        elif pos.x > 1100:
            self.ctx.controller.turn_by_distance(+50)
            self.turn_times += 1
            return self.round_wait(wait=0.5)
        else:
            self.last_distance = current_distance
            press_time = self.ctx.auto_battle_context.last_check_distance / 7.2  # See code.
            self.ctx.controller.move_w(press=True, press_time=press_time, release=True)
            self.move_times += 1
            self.last_distance_to_turn = None  # See code.
            return self.round_wait(wait=0.5)

    def _get_rid_of_stuck(self):
        log.info(*log_nt('This escape direction %(p0)s', p0=self.stuck_move_direction))
        if self.stuck_move_direction == 0:  # See code.
            self.ctx.controller.move_a(press=True, press_time=1, release=True)
        elif self.stuck_move_direction == 1:  # See code.
            self.ctx.controller.move_d(press=True, press_time=1, release=True)
        elif self.stuck_move_direction == 2:  # 1
            self.ctx.controller.move_s(press=True, press_time=1, release=True)
            self.ctx.controller.move_a(press=True, press_time=1, release=True)
            self.ctx.controller.move_w(press=True, press_time=1, release=True)
        elif self.stuck_move_direction == 3:  # 1
            self.ctx.controller.move_s(press=True, press_time=1, release=True)
            self.ctx.controller.move_d(press=True, press_time=1, release=True)
            self.ctx.controller.move_w(press=True, press_time=1, release=True)
        elif self.stuck_move_direction == 4:  # 2
            self.ctx.controller.move_s(press=True, press_time=2, release=True)
            self.ctx.controller.move_a(press=True, press_time=2, release=True)
            self.ctx.controller.move_w(press=True, press_time=2, release=True)
        elif self.stuck_move_direction == 5:  # 2
            self.ctx.controller.move_s(press=True, press_time=2, release=True)
            self.ctx.controller.move_d(press=True, press_time=2, release=True)
            self.ctx.controller.move_w(press=True, press_time=2, release=True)

    @node_from(from_name=Lng.OP_K_AFC09C80C9, status=STATUS_NO_NEED_SPECIAL_MOVE)
    @node_from(from_name=Lng.OP_K_9B813E3119)
    @operation_node(Lng.UI_AUTO_BATTLE, timeout_seconds=600, mute=True)
    def auto_battle(self) -> OperationRoundResult:
        self.move_times = 0
        self.turn_times = 0
        if self.ctx.auto_battle_context.last_check_end_result is not None:
            self.ctx.auto_battle_context.stop_auto_battle()
            return self.round_success(status=self.ctx.auto_battle_context.last_check_end_result)

        if self.ctx.auto_battle_context.with_distance_times >= 5:
            self.ctx.auto_battle_context.stop_auto_battle()
            return self.round_success(status=HollowBattle.STATUS_NEED_SPECIAL_MOVE)

        self.ctx.auto_battle_context.check_battle_state(
            self.last_screenshot, self.last_screenshot_time,
            check_battle_end_normal_result=True,
            check_battle_end_hollow_result=True,
            check_distance=True,
        )

        return self.round_wait(wait=self.ctx.battle_assistant_config.screenshot_interval)

    @node_from(from_name=Lng.UI_AUTO_BATTLE, status=Lng.STATUS_K_B683F1E5C8)
    @operation_node(Lng.OP_K_E1098BD174)
    def period_reward_full(self) -> OperationRoundResult:
        time.sleep(1)  # See code.
        self.run_record.period_reward_complete = True
        return self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-战斗', '结算周期上限-确认',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_E1098BD174)
    @node_from(from_name=Lng.UI_AUTO_BATTLE, status=Lng.STATUS_K_1D12221D50)
    @operation_node(Lng.OP_K_87F56F17EF)
    def after_battle(self) -> OperationRoundResult:
        # : 1. 2.
        time.sleep(2)

        # See code.
        result = self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-战斗', '结算周期上限-确认')
        if result.is_success:
            return self.round_wait()  # See code.

        area = self.ctx.screen_loader.get_area('零号空洞-战斗', '战斗结果-确定')
        result = self.round_by_ocr_and_click(self.last_screenshot, '确定', area=area)
        if result.is_success:
            return self.round_success(result.status, wait=1)

        # See code.
        self.round_by_click_area('零号空洞-战斗', '战斗结果-确定')
        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.UI_AUTO_BATTLE, status=Lng.STATUS_K_03D54467D2)
    @operation_node(Lng.STATUS_K_03D54467D2)
    def mission_complete(self) -> OperationRoundResult:
        # battle_context
        # : 1. 2.
        time.sleep(2)
        screen = self.screenshot()

        result = self.round_by_find_area(screen, '零号空洞-战斗', '通关-丁尼奖励')
        if not result.is_success:
            # See code.
            self.run_record.period_reward_complete = True
            self.save_screenshot()
        else:
            # See code.
            self.run_record.period_reward_complete = False

        return self.round_success(status=Lng.STATUS_K_03D54467D2)

    @node_from(from_name=Lng.OP_K_87F56F17EF)
    @operation_node(Lng.OP_K_536D0E8136)
    def update_level_info(self) -> OperationRoundResult:
        self.ctx.withered_domain.update_to_next_level()
        return self.round_success()

    @node_from(from_name=Lng.UI_AUTO_BATTLE, status=Lng.STATUS_K_11F77CC205)
    @operation_node(Lng.OP_K_45D4EB1375)
    def battle_fail(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '战斗画面', '战斗结果-撤退',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.UI_AUTO_BATTLE, success=False, status=Operation.STATUS_TIMEOUT)
    @node_from(from_name=Lng.OP_K_9B813E3119, success=False, status=STATUS_FAIL_TO_MOVE)
    @operation_node(Lng.STATUS_K_2AD676A008)
    def move_fail(self) -> OperationRoundResult:
        self.ctx.auto_battle_context.stop_auto_battle()

        result = self.round_by_find_area(self.last_screenshot, '零号空洞-战斗', '退出战斗')
        if result.is_success:
            return self.round_success(wait=0.5)  # See code.

        return self.round_by_click_area('战斗画面', '菜单',
                                        success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.STATUS_K_2AD676A008)
    @operation_node(Lng.OP_K_01B880E65D)
    def click_exit(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-战斗', '退出战斗',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_01B880E65D)
    @operation_node(Lng.OP_K_BA46AFC342)
    def click_exit_confirm(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-战斗', '退出战斗-确认',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_BA46AFC342)
    @operation_node(Lng.OP_K_426E2DAEDF, node_max_retry_times=20)
    def wait_exit(self) -> OperationRoundResult:
        return self.round_by_find_area(self.last_screenshot, '零号空洞-事件', '通关-完成',
                                       success_wait=2, retry_wait=1)  # See code.

    def check_distance_to_move(self, screen: MatLike) -> None:
        mr = self.ctx.auto_battle_context.check_battle_distance(screen, self.last_distance_to_turn)

        if mr is None:
            self.distance_pos = None
        else:
            self.distance_pos = mr.rect
            self.last_distance_to_turn = mr.data

    def handle_pause(self, e=None):
        self.ctx.auto_battle_context.stop_auto_battle()

    def handle_resume(self, e=None):
        if self.current_node.node is not None and self.current_node.node.cn == '自动战斗':
            self.ctx.auto_battle_context.resume_auto_battle()


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.withered_domain.init_before_run()
    ctx.run_context.start_running()
    op = HollowBattle(ctx)
    op.execute()


if __name__ == '__main__':
    __debug()

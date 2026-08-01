import time

from one_dragon.base.geometry.point import Point
from one_dragon.base.matcher.match_result import MatchResult
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import (
    OperationRoundResult,
    OperationRoundResultEnum,
)
from one_dragon.utils import str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from one_dragon.yolo.detect_utils import DetectFrameResult
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class NotoriousHuntMove(ZOperation):
    """
    Movement approach mechanism extracted from NotoriousHunt.
    Only handles pre-combat movement: approach target → interact/select buff → complete.

    The caller needs to handle: loading auto-battle commands, waiting for screen load, starting auto-battle.
    """

    def __init__(self, ctx: ZContext, buff_num: int = 3):
        """
        Pre-combat movement operation for Notorious Hunt

        Args:
            ctx: context
            buff_num: buff selection number 1~3, from left to right
        """
        ZOperation.__init__(
            self, ctx,
            op_name=gt(Lng.GAME_INFAMOUS_HUNT_BATTLE, 'game'),
        )
        self.buff_num: int = buff_num
        self.move_times: int = 0
        self.no_dis_times: int = 0

    @operation_node(Lng.OP_K_915018F275, is_start_node=True)
    def init_model(self) -> OperationRoundResult:
        """Load lost zone detection model to recognize white dots"""
        self.ctx.lost_void.init_lost_void_det_model()
        return self.round_success()

    @node_from(from_name=Lng.OP_K_915018F275)
    @operation_node(Lng.OP_K_6E90763D4C, node_max_retry_times=10)
    def first_move(self) -> OperationRoundResult:
        result = self._move_by_hint()
        if result.is_success:
            self.no_dis_times = 0
        elif result.result == OperationRoundResultEnum.RETRY:
            self.no_dis_times += 1
        return result

    def _move_by_hint(self) -> OperationRoundResult:
        """Move based on the distance displayed on the screen, stop when the interaction button appears."""
        if self.move_times >= 10:
            return self.round_fail()

        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-交互')
        if result.is_success:
            self.ctx.controller.interact(press=True, press_time=0.2, release=True)
            return self.round_success(status=result.status, wait=2)

        det_result: DetectFrameResult = self.ctx.lost_void.detector.run(
            self.last_screenshot, label_list=['0001-距离']
        )
        self.ctx.auto_battle_context.check_battle_distance(self.last_screenshot)
        distance_pos = None
        if len(det_result.results) > 0:
            distance_pos = Point(
                det_result.results[0].center[0],
                det_result.results[0].center[1],
            )

        battle_result = self.round_by_find_area(
            self.last_screenshot, '恶名狩猎', '标识-BOSS血条'
        )
        if battle_result.is_success:
            return self.round_success(battle_result.status)

        if distance_pos is None:
            self.ctx.controller.move_w(press=True, press_time=1, release=True)
            return self.round_retry(wait=1)

        current_distance = self.ctx.auto_battle_context.last_check_distance

        if self._turn_to_target(distance_pos):
            return self.round_wait(wait=0.5)
        else:
            log.info(*log_pt('Recognize distance: %(p0)s', current_distance))
            press_time = current_distance / 7.2
            press_time = min(press_time, 5)
            if press_time > 0:
                self.ctx.controller.move_w(
                    press=True, press_time=press_time, release=True
                )
                self.move_times += 1
                return self.round_wait(wait=0.5)
            else:
                return self.round_retry(status=Lng.STATUS_K_3FF8B90997, wait=1)

    def _turn_to_target(self, target: Point) -> bool:
        """Rotate based on the target's position."""
        if target.x < 760:
            self.ctx.controller.turn_by_distance(-100)
        elif target.x < 860:
            self.ctx.controller.turn_by_distance(-50)
        elif target.x < 910:
            self.ctx.controller.turn_by_distance(-25)
        elif target.x > 1160:
            self.ctx.controller.turn_by_distance(+100)
        elif target.x > 1060:
            self.ctx.controller.turn_by_distance(+50)
        elif target.x > 1010:
            self.ctx.controller.turn_by_distance(+25)
        else:
            return False
        return True

    @node_from(from_name=Lng.OP_K_6E90763D4C, status=Lng.STATUS_K_766ACDF8A0)
    @operation_node(Lng.OP_INTERACT)
    def move_and_interact(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-交互')
        if result.is_success:
            self.ctx.controller.interact(press=True, press_time=0.2, release=True)
            time.sleep(2)
            return self.round_retry()
        return self.round_success()

    @node_from(from_name=Lng.OP_INTERACT)
    @operation_node(Lng.UI_SELECT)
    def choose_buff(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-普通攻击')
        if result.is_success:
            return self.round_success()

        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-交互')
        if result.is_success:
            return self.round_success()

        ocr_result_map = self.ctx.ocr.run_ocr(self.last_screenshot)
        choose_mr_list: list[MatchResult] = []

        for ocr_result, mrl in ocr_result_map.items():
            if str_utils.find_by_lcs(gt(Lng.UI_SELECT, 'game'), ocr_result, percent=1):
                for mr in mrl:
                    choose_mr_list.append(mr)

        log.info(*log_nt('Current badge options count %(p0)d', p0=len(choose_mr_list)))

        if len(choose_mr_list) == 0:
            return self.round_retry('未识别到鸣徽选择', wait=1)

        choose_mr_list.sort(key=lambda x: x.left_top.x)

        to_choose_idx = self.buff_num - 1
        if to_choose_idx >= len(choose_mr_list):
            to_choose_idx = 0

        self.ctx.controller.click(choose_mr_list[to_choose_idx].center)
        return self.round_wait(wait=1)

    @node_from(from_name=Lng.UI_SELECT)
    @operation_node(Lng.OP_K_263EDAB14B, node_max_retry_times=18)
    def move_after_buff(self) -> OperationRoundResult:
        """After selecting a buff, move toward the white prompt point."""
        direction_arr = [
            2, 3, 3, 2, 0, 1, 1, 0,
            2, 0, 3, 3, 1, 1, 2, 2, 0, 3,
        ]
        result = self._move_by_hint()
        if result.result == OperationRoundResultEnum.RETRY:
            direction = direction_arr[self.no_dis_times % len(direction_arr)]
            if direction == 0:
                self.ctx.controller.move_w(press=True, press_time=0.5, release=True)
            elif direction == 1:
                self.ctx.controller.move_s(press=True, press_time=0.5, release=True)
            elif direction == 2:
                self.ctx.controller.move_a(press=True, press_time=0.5, release=True)
            elif direction == 3:
                self.ctx.controller.move_d(press=True, press_time=0.5, release=True)
            self.no_dis_times += 1
        else:
            self.no_dis_times = 0
        return result

    @node_from(from_name=Lng.OP_K_6E90763D4C, status=Lng.STATUS_K_D032924704)
    @node_from(from_name=Lng.UI_SELECT, success=False)
    @node_from(from_name=Lng.OP_K_263EDAB14B)
    @operation_node(Lng.OP_K_983DBB845A)
    def move_done(self) -> OperationRoundResult:
        return self.round_success()

import time
from typing import ClassVar

from cv2.typing import MatLike

from one_dragon.base.geometry.point import Point
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import cal_utils
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from one_dragon.yolo.detect_utils import DetectFrameResult, DetectObjectResult
from zzz_od.application.hollow_zero.lost_void.context.lost_void_detector import LostVoidDetector
from zzz_od.application.hollow_zero.lost_void.lost_void_challenge_config import LostVoidRegionType
from zzz_od.auto_battle import auto_battle_utils
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class MoveTargetWrapper:

    def __init__(
        self,
        detect_result: DetectObjectResult,
    ):
        self.is_mixed: bool = False  # See code.
        self.target_name_list: list[str] = [detect_result.detect_class.class_name[5:]]
        self.target_rect_list: list[Rect] = [Rect(detect_result.x1, detect_result.y1, detect_result.x2, detect_result.y2)]

        self.leftest_target_name: str = self.target_name_list[0]  # See code.
        self.entire_rect: Rect = self.target_rect_list[0]
        self.merge_parent = None  # See code.

    def merge_another_target(self, other) -> bool:
        """
        @return:
        """
        if other.is_mixed and other.merge_parent is not None:
            other: MoveTargetWrapper = other.merge_parent

        this = self
        if this.is_mixed and this.merge_parent is not None:
            this: MoveTargetWrapper = this.merge_parent

        is_merge = False
        for x in this.target_rect_list:
            for y in other.target_rect_list:
                if cal_utils.distance_between(x.center, y.center) < x.width * 2:
                    is_merge = True
                    break

            if is_merge:
                break

        if is_merge:
            this.is_mixed = True
            other.is_mixed = True
            other.merge_parent = this

            this.target_name_list.extend(other.target_name_list)
            this.target_rect_list.extend(other.target_rect_list)

            leftest_entry_idx = 0
            x1 = this.target_rect_list[0].x1
            y1 = this.target_rect_list[0].y1
            x2 = this.target_rect_list[0].x2
            y2 = this.target_rect_list[0].y2
            for i in range(len(this.target_rect_list)):
                rect = this.target_rect_list[i]

                if rect.x1 < x1:
                    x1 = rect.x1
                    leftest_entry_idx = i
                if rect.x2 > x2:
                    x2 = rect.x2
                if rect.y1 < y1:
                    y1 = rect.y1
                if rect.y2 > y2:
                    y2 = rect.y2

            self.leftest_target_name = this.target_name_list[leftest_entry_idx]
            self.entire_rect = Rect(x1, y1, x2, y2)

        return is_merge


class LostVoidMoveByDet(ZOperation):

    STATUS_IN_BATTLE: ClassVar[str] = '遭遇战斗'
    STATUS_ARRIVAL: ClassVar[str] = '到达目标'
    STATUS_NO_FOUND: ClassVar[str] = '未识别到目标'
    STATUS_CONTINUE: ClassVar[str] = '继续识别目标'
    STATUS_INTERACT: ClassVar[str] = '处于交互中'
    STATUS_NEED_DETECT: ClassVar[str] = '需要重新识别'

    def __init__(
        self,
        ctx: ZContext,
        current_region: LostVoidRegionType,
        target_type: str,
        stop_when_interact: bool = True,
        stop_when_disappear: bool = True,
        ignore_entry_list: list[str] | None = None,
        allow_arrival_by_interact_btn: bool = False,
    ):
        """
        data=LostVoidRegionType.label
        @param ctx:
        @param current_region:
        @param target_type:
        @param stop_when_interact:
        @param stop_when_disappear:
        @param ignore_entry_list:
        @param allow_arrival_by_interact_btn:
        """
        ZOperation.__init__(
            self,
            ctx,
            op_name=f'迷失之地-识别寻路-{target_type[5:]}',
            timeout_seconds=180,  # 3
        )

        self.current_region: LostVoidRegionType = current_region
        self.target_type: str = target_type
        self.stop_when_interact: bool = stop_when_interact  # See code.
        self.stop_when_disappear: bool = stop_when_disappear  # See code.
        self.ignore_entry_list: list[str] | None = ignore_entry_list
        self.allow_arrival_by_interact_btn: bool = allow_arrival_by_interact_btn

        # x
        # See code.
        self.choose_by_max_x: bool = self.current_region in [
            LostVoidRegionType.ENTRY,
        ]

        self.last_target_result: MoveTargetWrapper | None = None  # See code.
        self.last_target_name: str | None = None  # See code.
        self.same_target_times: int = 0  # See code.
        self.stuck_times: int = 0  # See code.
        self.total_turn_times: int = 0  # See code.

        self.last_save_debug_image_time: float = 0  # debug

        self.lost_target_during_move_times: int = 0  # See code.

        # See code.
        self.last_target_x: float | None = None  # x
        self.last_actual_turn_distance: int = 0  # See code.
        self.estimated_turn_ratio: float = 0.2  # See code.
        self.turn_calibration_count: int = 1  # See code.

        self._last_attack_btn_check_time: float = 0  # See code.

        self._reset_turn_calibration_status()

    def _reset_turn_calibration_status(self):
        """
        Reset turn calibration related status
        """
        self.last_target_x = None
        self.last_actual_turn_distance = 0
        self.estimated_turn_ratio = 0.2
        self.turn_calibration_count = 1

    def handle_not_in_world(self, screen: MatLike) -> OperationRoundResult:
        """
        -    
        :param screen:
        :return:
        """
        possible_screen_name_list = [
            '迷失之地-武备选择', '迷失之地-通用选择',
        ]
        screen_name = self.check_and_update_current_screen(screen, possible_screen_name_list)
        if screen_name is not None:
            return self.round_success(LostVoidMoveByDet.STATUS_INTERACT)
        else:
            return self.round_retry('未在大世界画面')

    @node_from(from_name=Lng.OP_K_FE65F8B6DC)
    @node_from(from_name=Lng.OP_K_49FC0AC82F, status=STATUS_CONTINUE)
    @operation_node(Lng.OP_K_96FEB87A80, node_max_retry_times=20, is_start_node=True)
    def turn_at_first(self) -> OperationRoundResult:
        in_world = self.ctx.lost_void.in_normal_world(self.last_screenshot)
        if not in_world:
            return self.handle_not_in_world(self.last_screenshot)

        frame_result = self.ctx.lost_void.detect_to_go(self.last_screenshot, screenshot_time=self.last_screenshot_time,
                                                       ignore_list=self.ignore_entry_list)

        if self.check_interact_stop(self.last_screenshot, frame_result):
            return self.round_success(LostVoidMoveByDet.STATUS_ARRIVAL, data=self.last_target_name)

        target_result = self.get_move_target(frame_result)

        if target_result is None:
            if self.last_target_result is not None:
                self._reset_turn_calibration_status()  # ，
                # See code.
                self.lost_target_during_move_times += 1
                # https://github.com/OneDragon-Anything/ZenlessZoneZero-OneDragon/issues/867
                if self.lost_target_during_move_times % 5 == 0:  # See code.
                    self.stuck_times += 1
                    self.get_out_of_stuck()
            self.last_target_result = None
            return self.round_success(LostVoidMoveByDet.STATUS_NO_FOUND)
        self.last_target_result = target_result
        pos = target_result.entire_rect.center
        turn = self.turn_to_target(pos)
        if turn:
            return self.round_wait('转动朝向目标', wait=0.5)

        # See code.
        auto_battle_utils.switch_to_best_agent_for_moving(self.ctx)
        return self.round_success('开始移动')

    @node_from(from_name=Lng.OP_K_96FEB87A80, status=Lng.STATUS_K_846C7CBB5A)
    @operation_node(Lng.UI_K_68D982A1CC)
    def move_towards(self) -> OperationRoundResult:
        frame_result: DetectFrameResult = self.ctx.lost_void.detect_to_go(
            self.last_screenshot, screenshot_time=self.last_screenshot_time,
            ignore_list=self.ignore_entry_list)

        if self.check_interact_stop(self.last_screenshot, frame_result):
            self.ctx.controller.stop_moving_forward()
            return self.round_success(data=self.last_target_name, wait=0.5)

        target_result = self.get_move_target(frame_result)

        if target_result is None:
            if self.target_type == LostVoidDetector.CLASS_ENTRY:
                # See code.
                another_result = self.ctx.lost_void.detector.get_result_by_x(frame_result, LostVoidDetector.CLASS_DISTANCE)
                if another_result is not None:
                    return self.round_success(status=LostVoidMoveByDet.STATUS_NEED_DETECT)

                another_result = self.ctx.lost_void.detector.get_result_by_x(frame_result, LostVoidDetector.CLASS_INTERACT)
                if another_result is not None:
                    return self.round_success(status=LostVoidMoveByDet.STATUS_NEED_DETECT)

            self.lost_target_during_move_times += 1
            # See code.
            # 1.6 issues #867
            if self.lost_target_during_move_times % 10 == 0:  # See code.
                self.stuck_times += 1
                self.get_out_of_stuck()

            return self.round_success(LostVoidMoveByDet.STATUS_NO_FOUND)

        is_stuck = self.check_stuck(target_result)
        if is_stuck is not None:
            return is_stuck

        self.last_target_result = target_result
        self.last_target_name = target_result.leftest_target_name
        self.turn_to_target(target_result.entire_rect.center, is_moving=True)
        self.ctx.controller.start_moving_forward()

        return self.round_wait('移动中', wait_round_time=0.1)

    def turn_to_target(self, target: Point, is_moving: bool = False, calibration_axis: str = 'x') -> bool:
        """
        According to the target position, use adaptive algorithm to rotate.
        :param target: target position
        :param is_moving: whether moving. When moving, use more conservative steering strategy.
        :param calibration_axis: calibration axis. Can be 'xy', 'x', 'y'. Default is 'xy'.
        :return: whether rotation was performed.
        """
        if is_moving:
            # ，，
            self.turn_calibration_count = 1
            min_turn = 5
            max_turn = 15
        else:
            # ，、
            min_turn = 5
            max_turn = 200

        screen_center_x = self.ctx.controller.standard_width / 2
        screen_center_y = self.ctx.controller.standard_height / 2
        diff_x = target.x - screen_center_x
        diff_y = target.y - screen_center_y

        turn_distance_x = 0
        if 'x' in calibration_axis:
            # --- X () ---
            if abs(diff_x) > 50:
                # ，
                if self.last_target_x is not None and self.last_actual_turn_distance != 0:
                    last_diff_x = self.last_target_x - screen_center_x
                    actual_pixel_moved = diff_x - last_diff_x

                    # ()，，
                    if last_diff_x * diff_x < 0:
                        self.estimated_turn_ratio *= 0.5
                        self.turn_calibration_count = 1
                    # ：
                    elif abs(actual_pixel_moved) > 1:
                        current_ratio = abs(self.last_actual_turn_distance / actual_pixel_moved)
                        if self.turn_calibration_count == 1:  # ，
                            self.estimated_turn_ratio = current_ratio
                        else:  # ，
                            n = self.turn_calibration_count
                            self.estimated_turn_ratio = (self.estimated_turn_ratio * (n - 1) + current_ratio) / n
                        self.turn_calibration_count += 1

                # ，，
                if self.turn_calibration_count == 1:
                    turn_distance_x = 5 if diff_x > 0 else -5
                    self.turn_calibration_count += 1
                else:
                    turn_distance_x = int(diff_x * self.estimated_turn_ratio)

                # ，
                if 0 < abs(turn_distance_x) < min_turn:
                    turn_distance_x = min_turn if turn_distance_x > 0 else -min_turn
                elif abs(turn_distance_x) > max_turn:
                    turn_distance_x = max_turn if turn_distance_x > 0 else -max_turn

        turn_distance_y = 0
        if 'y' in calibration_axis:
            # --- Y (，) ---
            # diff_y  -300
            target_y = -300
            # ，
            dead_zone = 100

            if diff_y > target_y + dead_zone:
                # ，
                turn_distance_y = 20  # See code.
            elif diff_y < target_y - dead_zone:
                # ，
                turn_distance_y = -20 # See code.
            else:
                # ，Y
                turn_distance_y = 0

        # --- ， ---
        if turn_distance_x == 0 and turn_distance_y == 0:
            return False

        # ---  ---
        if self.ctx.env_config.is_debug:
            log.debug(*log_pt('Steering command: X=%(p0)s, Y=%(p1)s, current X ratio: %(p2)s, moving: %(p3)s, calibration axis: %(p4)s', turn_distance_x, turn_distance_y, self.estimated_turn_ratio, is_moving, calibration_axis))

        # See code.
        self.ctx.controller.move_mouse_relative(turn_distance_x, turn_distance_y)

        self.total_turn_times += 1

        # X
        self.last_target_x = target.x
        self.last_actual_turn_distance = turn_distance_x

        return True
    def get_move_target(self, frame_result: DetectFrameResult) -> MoveTargetWrapper | None:
        """
        @param frame_result: 
        @return:
        """
        if self.target_type != LostVoidDetector.CLASS_ENTRY:
            detect_result = self.ctx.lost_void.detector.get_result_by_x(frame_result, self.target_type,
                                                                        by_max_x=self.choose_by_max_x)
            if detect_result is not None:
                return MoveTargetWrapper(detect_result)
            else:
                return None
        else:
            entry_target = self.get_entry_target(frame_result)
            if entry_target is not None:
                return entry_target

            detect_result = self.ctx.lost_void.detector.get_result_by_x(frame_result, self.target_type,
                                                                        by_max_x=self.choose_by_max_x)

        return None

    def get_entry_target(self, frame_result: DetectFrameResult) -> MoveTargetWrapper | None:
        """
        @param frame_result: 
        @return:
        """
        entry_list: list[MoveTargetWrapper] = []
        for result in frame_result.results:
            if result.detect_class.class_name in [LostVoidDetector.CLASS_INTERACT, LostVoidDetector.CLASS_DISTANCE]:
                continue

            new_item = MoveTargetWrapper(result)
            entry_list.append(new_item)

        # See code.
        for x in entry_list:
            for y in entry_list:
                if x == y:
                    continue
                x.merge_another_target(y)

        # See code.
        entry_list = [
            i
            for i in entry_list
            if i.merge_parent is None
        ]

        if self.last_target_result is not None:  # See code.
            result = self.get_same_as_last_target(entry_list)
            if result is not None:
                return result

        not_mixed_entry_list = [item for item in entry_list if not item.is_mixed]
        mixed_entry_list = [item for item in entry_list if item.is_mixed]
        if len(not_mixed_entry_list) > 0:
            return self.ctx.lost_void.get_entry_by_priority(not_mixed_entry_list)
        elif len(mixed_entry_list) > 0:
            return self.ctx.lost_void.get_entry_by_priority(mixed_entry_list)
        else:
            return None

    def check_stuck(self, new_target: MoveTargetWrapper) -> OperationRoundResult | None:
        """
        @return:
        """
        if self.last_target_result is None or new_target is None:
            self.same_target_times = 0
            return None

        if self.last_target_result.leftest_target_name != new_target.leftest_target_name:
            self.same_target_times = 0
            return None

        dis = cal_utils.distance_between(self.last_target_result.entire_rect.center, new_target.entire_rect.center)
        if dis < 20:
            self.same_target_times += 1

        if self.same_target_times >= 50:
            self.ctx.controller.stop_moving_forward()
            self.stuck_times += 1
            self.same_target_times = 0
            if self.stuck_times > 12:
                return self.round_fail('无法脱困')
            else:
                return self.round_success('尝试脱困')
        else:
            return None

    @node_from(from_name=Lng.UI_K_68D982A1CC, status=Lng.STATUS_K_654D230D2A)
    @operation_node(Lng.OP_K_FE65F8B6DC)
    def get_out_of_stuck(self) -> OperationRoundResult:
        """
        @return:
        """
        # See code.
        auto_battle_utils.switch_to_best_agent_for_moving(self.ctx)
        # See code.
        self.ctx.controller.normal_attack(press=True, press_time=0.2, release=True)

        if self.stuck_times % 6 == 1:  # See code.
            self.ctx.controller.move_a(press=True, press_time=1, release=True)
        elif self.stuck_times % 6 == 2:  # See code.
            self.ctx.controller.move_d(press=True, press_time=1, release=True)
        elif self.stuck_times % 6 == 3:  # 1
            self.ctx.controller.move_s(press=True, press_time=1, release=True)
            self.ctx.controller.move_a(press=True, press_time=1, release=True)
            self.ctx.controller.move_w(press=True, press_time=1, release=True)
        elif self.stuck_times % 6 == 4:  # 1
            self.ctx.controller.move_s(press=True, press_time=1, release=True)
            self.ctx.controller.move_d(press=True, press_time=1, release=True)
            self.ctx.controller.move_w(press=True, press_time=1, release=True)
        elif self.stuck_times % 6 == 5:  # 2
            self.ctx.controller.move_s(press=True, press_time=2, release=True)
            self.ctx.controller.move_a(press=True, press_time=2, release=True)
            self.ctx.controller.move_w(press=True, press_time=2, release=True)
        elif self.stuck_times % 6 == 0:  # 2
            self.ctx.controller.move_s(press=True, press_time=2, release=True)
            self.ctx.controller.move_d(press=True, press_time=2, release=True)
            self.ctx.controller.move_w(press=True, press_time=2, release=True)

        return self.round_success()

    def check_interact_stop(self, screen: MatLike, frame_result: DetectFrameResult) -> bool:
        """
        Determine whether to stop for interaction.
        1. Check interact button first, if present return True.
        2. Detect whether icon has become larger, if so return True.
        3. Check if normal attack button is lost, if lost then stop (stop action triggered at most once every 5 seconds).
        @param screen: game screen
        @param frame_result: recognition result
        @return:
        """
        if not self.stop_when_interact:
            return False

        # 1.
        result = self.round_by_find_area(screen, '战斗画面', '按键-交互')
        if not result.is_success:
            # ，
            result = self.round_by_find_area(screen, '战斗画面', '按键-普通攻击')
            if not result.is_success:
                # ，5
                current_time = time.time()
                if current_time - self._last_attack_btn_check_time >= 5:
                    # ，
                    self._last_attack_btn_check_time = current_time
                    self.ctx.controller.stop_moving_forward()
                    time.sleep(0.5)
            return False

        if self.allow_arrival_by_interact_btn:
            return True

        # 2.
        for result in frame_result.results:
            if result.detect_class.class_name == LostVoidDetector.CLASS_DISTANCE:
                # []
                continue

            if result.detect_class.class_name == LostVoidDetector.CLASS_INTERACT:
                min_width = 70  # See code.
            else:
                min_width = 50  # See code.

            if result.width > min_width and result.height > min_width:
                return True

        return False

    @node_from(from_name=Lng.OP_K_96FEB87A80, status=STATUS_NO_FOUND)
    @node_from(from_name=Lng.UI_K_68D982A1CC, status=STATUS_NO_FOUND)
    @operation_node(Lng.OP_K_49FC0AC82F)
    def handle_no_target(self) -> OperationRoundResult:
        self.ctx.controller.stop_moving_forward()
        time.sleep(0.5)
        self.screenshot()  # See code.
        self._reset_turn_calibration_status()  # ，

        if self.stop_when_interact:  # See code.
            # See code.
            in_battle = self.ctx.lost_void.check_battle_encounter_in_period(1)
            if in_battle:
                return self.round_success(LostVoidMoveByDet.STATUS_IN_BATTLE)


        if self.stop_when_disappear:
            return self.round_success(LostVoidMoveByDet.STATUS_ARRIVAL, data=self.last_target_name)

        frame_result: DetectFrameResult = self.ctx.lost_void.detect_to_go(
            self.last_screenshot, screenshot_time=self.last_screenshot_time,
            ignore_list=self.ignore_entry_list)
        if self.check_interact_stop(self.last_screenshot, frame_result):
            result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-交互')
            if result.is_success:
                return self.round_success(LostVoidMoveByDet.STATUS_ARRIVAL, data=self.last_target_name)

        # See code.
        if self.ctx.env_config.is_debug and self.last_screenshot_time - self.last_save_debug_image_time > 5:
            self.last_save_debug_image_time = self.last_screenshot_time
            self.save_screenshot(prefix='lost_void_move_by_det')

        if self.last_target_result is not None:
            # See code.
            self.ctx.controller.move_w(press=True, press_time=0.5, release=True)
            self.last_target_result = None

        # See code.
        self.total_turn_times += 1
        if self.total_turn_times >= 100:  # See code.
            return self.round_fail(LostVoidMoveByDet.STATUS_NO_FOUND)

        self.ctx.controller.turn_by_distance(-200)
        # 0.5
        in_battle = self.ctx.lost_void.check_battle_encounter_in_period(0.5)
        if in_battle:
            return self.round_success(LostVoidMoveByDet.STATUS_IN_BATTLE)

        return self.round_success(LostVoidMoveByDet.STATUS_CONTINUE)

    def get_same_as_last_target(self, entry_list: list[MoveTargetWrapper]) -> MoveTargetWrapper | None:
        """
        @param entry_list:
        @return:
        """
        nearest_result: MoveTargetWrapper | None = None
        for entry in entry_list:
            if len(entry.target_name_list) != len(self.last_target_result.target_name_list):
                continue

            # See code.
            if entry.leftest_target_name != self.last_target_result.leftest_target_name:
                continue

            if nearest_result is None:
                nearest_result = entry
                continue

            entry_dis = abs(cal_utils.distance_between(entry.entire_rect.center, self.last_target_result.entire_rect.center))
            nearest_dis = abs(cal_utils.distance_between(nearest_result.entire_rect.center, self.last_target_result.entire_rect.center))
            if entry_dis < nearest_dis:
                nearest_result = entry

        return nearest_result

    def handle_pause(self) -> None:
        ZOperation.handle_pause(self)
        self.ctx.controller.stop_moving_forward()

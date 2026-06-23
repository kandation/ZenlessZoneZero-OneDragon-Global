import time

from one_dragon.base.geometry.point import Point
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_base import OperationResult
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import cal_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from zzz_od.application.world_patrol import world_patrol_const
from zzz_od.application.world_patrol.mini_map_wrapper import MiniMapWrapper
from zzz_od.application.world_patrol.operation.transport_by_3d_map import (
    TransportBy3dMap,
)
from zzz_od.application.world_patrol.world_patrol_area import WorldPatrolLargeMap
from zzz_od.application.world_patrol.world_patrol_config import WorldPatrolConfig
from zzz_od.application.world_patrol.world_patrol_route import (
    WorldPatrolOperation,
    WorldPatrolOpType,
    WorldPatrolRoute,
)
from zzz_od.auto_battle import auto_battle_utils
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.turning.turn_compensation import AngleTurnCompensator
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class WorldPatrolRunRoute(ZOperation):
    """
    执行锄大地的一条路线。

    整体流程：
    1. 从大世界开始，按路线配置传送到起点，并记录当前路线起点。
    2. 按路线指令循环移动：裁剪小地图、计算当前坐标、过滤异常跳变和方向偏离的候选、
       折算并下发转向，到达途径点后点刹校准并继续前进，到达终点推进指令下标。
    3. 小地图被战斗遮挡时进入自动战斗；战斗结束后切回行走位，校准视角并继续路线。
    4. 全部指令完成后交回上层应用，由上层记录完成路线或处理失败重试。

    异常处理：
    - 坐标计算失败：分时间档处理，先停盲走，再尝试脱困，仍未恢复则返回路线重试状态。
    - 有坐标但原地卡住：优先回溯到上一个路线点；回溯不可用或超时后再执行脱困动作。
    - 重试同一路线时若再次卡住：可跳过该路线、不再脱困（由用户配置决定），避免在同一处反复重启。
    - 战斗阶段若既没有战斗信号、交互按键提示，也没有小地图，则累积为界面消失卡死并交给上层处理。

    定位与转向：
    - 候选过滤先按本轮合理位移上限拒绝异常跳变；长时间 no-pos 后该上限会随搜索窗口放宽，
      再检查移动方向是否落在上一帧朝向加上一次转向指令的允许范围内。
    - 转向补偿器只用上一轮的转向样本校准本轮下发幅度；战斗打断后清理样本，不重置学到的比例。
    """

    STATUS_UI_DISAPPEARED: str = '疑似界面消失卡死'

    def __init__(
        self,
        ctx: ZContext,  # ，、
        route: WorldPatrolRoute,  # ，
        start_idx: int = 0,  # （）
        is_restarted: bool = False,  # （）
    ):
        ZOperation.__init__(self, ctx, op_name=gt(Lng.OP_K_AA98466B20))

        self.config: WorldPatrolConfig = self.ctx.run_context.get_config(
            app_id=world_patrol_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        self.route: WorldPatrolRoute = route
        self.is_restarted: bool = is_restarted  # See code.
        self.current_large_map: WorldPatrolLargeMap | None = self.ctx.world_patrol_service.get_route_large_map(route)
        self.current_idx: int = start_idx
        self.current_pos: Point = Point(0, 0)

        # See code.
        self.backtrack_active: bool = False  # See code.
        self.backtrack_target: Point | None = None  # See code.
        self.backtrack_deadline: float = 0  # See code.
        self.last_backtrack_target: Point | None = None  # （）
        self.route_start_pos: Point | None = None  # （）

        # See code.
        self.stuck_move_direction: int = 0  # See code.
        self.route_op_start_time: float = 0  # See code.
        self.no_pos_start_time: float = 0  # See code.
        self.stuck_pos: Point = self.current_pos  # See code.
        self.stuck_pos_start_time: float = 0  # See code.
        self.pos_stuck_attempts: int = 0  # See code.

        # See code.
        self.in_battle: bool = False  # See code.
        self.last_check_battle_time: float = 0  # See code.
        self.ui_disappear_start_time: float = 0  # See code.

        # See code.
        self.turn_compensator = AngleTurnCompensator(self.ctx.controller)
        self.last_angle: float | None = None  # See code.
        self.last_angle_diff_command: float | None = None  # See code.

    # （//）
    REACH_DISTANCE: int = 10

    @operation_node(Lng.OP_K_606FBC0F06, is_start_node=True)
    def back_at_first(self) -> OperationRoundResult:
        """运行路线前：确保当前在大世界画面，再进行后续传送"""
        if self.current_idx != 0:
            return self.round_success(status='DEBUG')

        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_606FBC0F06)
    @operation_node(Lng.OP_TELEPORT)
    def transport(self) -> OperationRoundResult:
        """传送到目标点：内部最后一步(等待画面加载)也会调用 BackToNormalWorld 等待传送加载完成"""
        op = TransportBy3dMap(self.ctx, self.route.tp_area, self.route.tp_name)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_606FBC0F06, status='DEBUG')
    @node_from(from_name=Lng.OP_TELEPORT)
    @operation_node(Lng.OP_K_C221CA9CB1)
    def set_start_idx(self) -> OperationRoundResult:
        # ，（ None）
        start_pos = self.ctx.world_patrol_service.get_route_pos_before_op_idx(self.route, self.current_idx)
        if start_pos is None:
            # ，
            log.error(*log_nt('Initial coordinates not found, please check route configuration'))
            return self.round_fail(status=Lng.STATUS_K_5C45C72102)
        # ，，
        self.ctx.controller.stop_moving_forward()
        auto_battle_utils.switch_to_best_agent_for_moving(self.ctx)
        self.current_pos = start_pos
        self.route_start_pos = start_pos  # See code.
        self.ctx.controller.turn_vertical_by_distance(300)
        return self.round_success(wait=1)

    @node_from(from_name=Lng.OP_K_C221CA9CB1)
    @node_from(from_name=Lng.OP_K_82A3087679)
    @operation_node(Lng.OP_K_0B2400CE14)
    def run_op(self) -> OperationRoundResult:
        """
        执行一个个的指令
        Returns:
        """
        if self.current_idx >= len(self.route.op_list):
            return self.round_success(status=Lng.STATUS_K_7A86F8D20E)

        op = self.route.op_list[self.current_idx]
        next_op = self.route.op_list[self.current_idx + 1] if self.current_idx + 1 < len(self.route.op_list) else None
        mini_map = self.ctx.world_patrol_service.cut_mini_map(self.last_screenshot)

        if not mini_map.play_mask_found:
            return self.round_success(status=Lng.STATUS_K_C8458E2D28)

        if op.op_type == WorldPatrolOpType.MOVE:
            is_next_move = next_op is not None and next_op.op_type == WorldPatrolOpType.MOVE
            return self.handle_move(op, mini_map, is_next_move)
        else:
            return self.round_fail(status=f'未知指令类型 {op.op_type}')

    def handle_move(
        self,
        op: WorldPatrolOperation,
        mini_map: MiniMapWrapper,
        is_next_move: bool,
    ) -> OperationRoundResult:
        """
        处理移动指令的核心逻辑
        """
        # 1. ，/
        result = self._update_current_pos(mini_map)
        if result is not None:
            return result

        # See code.
        if self.backtrack_active and self._backtrack_step(self.current_pos, emit_log=True) == 'reached':
            return self.round_wait(status='回溯成功，已到达回溯点')

        # 2.
        target_pos = (
            self.backtrack_target
            if (self.backtrack_active and self.backtrack_target is not None)
            else Point(int(op.data[0]), int(op.data[1]))
        )
        self._turn_and_move(target_pos, mini_map)

        # 3.
        # See code.
        if (not self.backtrack_active) and cal_utils.distance_between(self.current_pos, target_pos) < self.REACH_DISTANCE:
            self.current_idx += 1
            if is_next_move:
                # ，，
                self.ctx.controller.stop_moving_forward()
                time.sleep(0.01)
                self.ctx.controller.start_moving_forward()
            # ，
            if self.pos_stuck_attempts > 0:
                log.info(*log_nt('Reached target point, reset escape count'))
                self.pos_stuck_attempts = 0
            return self.round_wait(status=f'已到达目标点 {target_pos}')

        return self.round_wait(status=f'当前坐标 {self.current_pos} 角度 {mini_map.view_angle} 目标点 {target_pos}',
                       wait_round_time=0.3,  # ，
                       )

    def _update_current_pos(self, mini_map: MiniMapWrapper) -> Point | OperationRoundResult | None:
        """
        更新当前位置，并处理无法计算坐标的情况
        :param mini_map: 小地图信息
        :return: 成功则返回新的坐标点，失败则返回 OperationRoundResult
        """
        if self.current_large_map is None:
            log.error(*log_nt('Missing map data, cannot compute coordinates'))
            raise RuntimeError('缺少大地图数据，路线配置错误')
        # ，，
        if self.no_pos_start_time == 0:
            move_seconds = 0
        else:
            move_seconds = self.last_screenshot_time - self.no_pos_start_time
        move_seconds += 1  # See code.
        move_distance = move_seconds * 50  # See code.
        mini_map_d = mini_map.rgb.shape[0]
        possible_rect = Rect(
            int(self.current_pos.x - move_distance - mini_map_d),
            int(self.current_pos.y - move_distance - mini_map_d),
            int(self.current_pos.x + move_distance + mini_map_d),
            int(self.current_pos.y + move_distance + mini_map_d),
        )

        # （）
        next_pos = self.ctx.world_patrol_service.cal_pos(
            self.current_large_map,
            mini_map,
            possible_rect,
        )
        if next_pos is not None and not self._is_next_pos_valid(next_pos, move_distance):
            next_pos = None

        if next_pos is None:
            # See code.
            no_pos_seconds = 0 if self.no_pos_start_time == 0 else self.last_screenshot_time - self.no_pos_start_time
            if self.no_pos_start_time == 0:
                # ，
                self.no_pos_start_time = self.last_screenshot_time
            # ：
            elif no_pos_seconds > 13.5:
                return self.round_fail(status=Lng.STATUS_K_A50FB4BA5D)
            # ：（）
            elif no_pos_seconds > 4.5:
                # ，，
                if self.is_restarted:
                    return self.round_fail(status=Lng.STATUS_K_A50FB4BA5D)
                self._do_unstuck_move('no-pos')
            # ：，
            elif no_pos_seconds > 1.5:
                self.ctx.controller.stop_moving_forward()

            self.ctx.controller.turn_vertical_by_distance(300)

            return self.round_wait(status=f'坐标计算失败 持续 {no_pos_seconds:.2f} 秒')
        else:
            self.no_pos_start_time = 0  # ，

            if self._process_stuck_with_pos(next_pos):
                return self.round_fail(status=Lng.STATUS_K_E62A7245D6)

            self.current_pos = next_pos
            return None

    def _is_next_pos_valid(self, next_pos: Point, move_distance: float) -> bool:
        """
        判断匹配的下一个坐标是否合法
        1. 距离检查：防止基准点错误导致的大幅跳跃
        2. 角度检查：根据上一坐标、朝向、转向等判断方向是否合理
        Args:
            next_pos: 匹配的坐标
            move_distance: 本帧允许的合理位移上限
        Returns:
            bool: True 表示坐标合法，False 表示坐标非法
        """
        pos_distance = cal_utils.distance_between(self.current_pos, next_pos)
        if pos_distance > move_distance:
            log.info(*log_pt('Coordinate jump too large, discarded %(p0)s distance %(p1)s allowed %(p2)s', next_pos, pos_distance, move_distance))
            return False
        if not self._is_next_pos_in_angle_range(next_pos):
            log.info(*log_pt('Coordinate deviation discarded %(p0)s', next_pos))
            return False
        return True

    def _is_next_pos_in_angle_range(self, next_pos: Point) -> bool:
        """
        根据上一坐标、朝向、转向等 判断当前坐标计算结果是否偏离方向
        Args:
            next_pos: 匹配的坐标
        Returns:
            bool: True 表示坐标合法，False 表示坐标非法
        """
        if self.last_angle is None or self.last_angle_diff_command is None:
            return True

        # See code.
        # 2050，OCR
        if cal_utils.distance_between(self.current_pos, next_pos) < 50:
            return True

        # 0
        move_angle = cal_utils.calculate_direction_angle(self.current_pos, next_pos)

        if self.last_angle_diff_command < 0:
            # See code.
            if move_angle <= self.last_angle:
                # =45 =-90 =5 =5-45
                move_angle_diff = move_angle - self.last_angle
            else:
                # =45 =-90 =355 =355-360-45
                move_angle_diff = move_angle - 360 - self.last_angle
        else:
            # See code.
            if move_angle >= self.last_angle:
                # =300 =90 =350 =350-300
                move_angle_diff = move_angle - self.last_angle
            else:
                # =300 =90 =40 =40+360-300
                move_angle_diff = move_angle + 360 - self.last_angle

        # See code.
        # See code.
        # 1030，OCR
        allow_angle_diff = 30

        if self.last_angle_diff_command < 0:
            return allow_angle_diff >= move_angle_diff >= self.last_angle_diff_command - allow_angle_diff
        else:
            return -allow_angle_diff <= move_angle_diff <= self.last_angle_diff_command + allow_angle_diff

    def _process_stuck_with_pos(self, next_pos: Point) -> bool:
        """
        处理有坐标但卡住的情况
        Returns:
            bool: True 表示达到脱困上限，重启当前路线；False 表示已处理或无需处理
        """
        # （，，）
        if cal_utils.distance_between(next_pos, self.stuck_pos) < self.REACH_DISTANCE:
            if self.stuck_pos_start_time == 0:
                self.stuck_pos_start_time = self.last_screenshot_time
            elif self.last_screenshot_time - self.stuck_pos_start_time > 2:
                self.ctx.controller.stop_moving_forward()
                # ，
                if self.is_restarted:
                    log.error(*log_nt('[with-pos] Stuck again, skip current route'))
                    return True
                # See code.
                status = self._backtrack_step(next_pos, emit_log=True)
                if status in ('unavailable', 'expired'):
                    # /，（）
                    self._do_unstuck_move('with-pos')
                    self.pos_stuck_attempts += 1
                    if self.pos_stuck_attempts >= 6:  # See code.
                        log.info(*log_nt('[with-pos] Stuck, restart current route'))
                        self.pos_stuck_attempts = 0
                        return True
                elif status == 'started':
                    pass
                # ，，
                self.stuck_pos = Point(0, 0)
                self.stuck_pos_start_time = 0
        else:
            self.stuck_pos = next_pos
            self.stuck_pos_start_time = 0
        return False

    def _turn_and_move(self, target_pos: Point, mini_map: MiniMapWrapper):
        """
        根据目标点执行转向和移动
        """
        current_angle = mini_map.view_angle
        if current_angle is None:
            # ，
            self.last_angle = None
            self.last_angle_diff_command = None
            self.ctx.controller.start_moving_forward()  # ，
            return

        target_angle = cal_utils.calculate_direction_angle(self.current_pos, target_pos)
        angle_diff = cal_utils.angle_delta(current_angle, target_angle)

        if self.last_angle is not None and self.last_angle_diff_command is not None:
            # ，
            self.turn_compensator.learn(self.last_angle, self.last_angle_diff_command, current_angle)

        effective_angle_diff = angle_diff * self.turn_compensator.scale
        if abs(effective_angle_diff) > 90:
            # ，
            self.ctx.controller.stop_moving_forward()

        if abs(effective_angle_diff) < 2:
            # ，
            calibrated_angle_diff = 0
        else:
            # 45
            calibrated_angle_diff = self.turn_compensator.turn(angle_diff, max_abs_angle_diff=45)

        # See code.
        self.last_angle = current_angle
        self.last_angle_diff_command = calibrated_angle_diff

        # See code.
        self.ctx.controller.start_moving_forward()

    def _backtrack_step(self, next_pos: Point, emit_log: bool = False) -> str:
        """
        智能回溯：推进一次“折返到上一个目标点”的状态机
        :param next_pos: 当前计算出的角色坐标
        :param emit_log: 是否输出通用日志
        :return:状态字符串：'started'（开始回溯）、'ongoing'（正在回溯）、'reached'（回溯成功）、
                           'expired'（回溯超时）、'unavailable'（回溯跳过）
        """
        now = self.last_screenshot_time

        # ： unavailable  started
        if not self.backtrack_active or self.backtrack_target is None:
            prev_pos = self.ctx.world_patrol_service.get_route_pos_before_op_idx(self.route, self.current_idx)
            if prev_pos is None and self.route_start_pos is not None:
                prev_pos = self.route_start_pos
            last_target = self.last_backtrack_target
            same_as_last = (
                prev_pos is not None
                and last_target is not None
                and prev_pos.x == last_target.x
                and prev_pos.y == last_target.y
            )
            if prev_pos is None or same_as_last:
                if emit_log and same_as_last:
                    log.info(*log_nt('Backtrack skipped, point same as last'))
                return 'unavailable'

            if emit_log:
                log.info(*log_pt('Attempting to backtrack to previous target %(p0)s', prev_pos))
            self.backtrack_active = True
            self.backtrack_target = prev_pos
            self.backtrack_deadline = now + 15.0
            self.ctx.controller.start_moving_forward()
            return 'started'

        # ： ongoing， reached / expired
        distance = cal_utils.distance_between(next_pos, self.backtrack_target)
        reached = distance < self.REACH_DISTANCE
        expired = now >= self.backtrack_deadline
        if not reached and not expired:
            if emit_log:
                log.debug(*log_pt('Backtracking, distance to target %(p0)s, remaining %(p1)s seconds', distance, self.backtrack_deadline - now))
            return 'ongoing'
        target = self.backtrack_target
        if reached:
            self.ctx.controller.stop_moving_forward()
            if emit_log:
                log.info(*log_pt('Backtrack succeeded, reached %(p0)s', target))
        elif emit_log:
            log.info(*log_nt('Backtrack timeout'))
        # See code.
        self.last_backtrack_target = self.backtrack_target
        self.backtrack_active = False
        self.backtrack_target = None
        self.backtrack_deadline = 0
        return 'reached' if reached else 'expired'

    def _do_unstuck_move(self, tag: str):
        """
        执行一次脱困动作，自动切换角色并按 stuck_move_direction 选择方向
        tag: 日志标记（如 'with-pos' 或 'no-pos')
        """
        # ，（/）
        self.ctx.auto_battle_context.switch_next()
        if tag == 'with-pos':
            log.info(*log_pt('[%(p0)s] Escape attempt %(p1)s/6, direction %(p2)s', tag, self.pos_stuck_attempts + 1, self.stuck_move_direction))
        else:
            log.info(*log_pt('[%(p0)s] Current escape direction %(p1)s', tag, self.stuck_move_direction))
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
        self.stuck_move_direction += 1
        if self.stuck_move_direction > 5:
            self.stuck_move_direction = 0

    @node_from(from_name=Lng.OP_K_0B2400CE14, status=Lng.STATUS_K_C8458E2D28)
    @operation_node(Lng.OP_K_5C3AFC4137)
    def init_auto_battle(self) -> OperationRoundResult:
        self.ctx.controller.stop_moving_forward()
        if self.ctx.auto_battle_context.auto_op is None:
            # WorldPatrolApp
            self.ctx.auto_battle_context.init_auto_op(self.config.auto_battle)

        self.in_battle = True
        self.ui_disappear_start_time = 0
        self.ctx.auto_battle_context.start_auto_battle()
        return self.round_success()

    @node_from(from_name=Lng.OP_K_5C3AFC4137)
    @operation_node(Lng.UI_AUTO_BATTLE, mute=True)
    def auto_battle(self) -> OperationRoundResult:
        if self.ctx.auto_battle_context.last_check_end_result is not None:
            self.ctx.auto_battle_context.stop_auto_battle()
            return self.round_success(status=self.ctx.auto_battle_context.last_check_end_result)

        self.ctx.auto_battle_context.check_battle_state(
            self.last_screenshot, self.last_screenshot_time,
            check_battle_end_normal_result=True)

        # 1
        if self.last_screenshot_time - self.last_check_battle_time > 1:
            self.last_check_battle_time = self.last_screenshot_time
            if self.ctx.auto_battle_context.last_check_in_battle:
                self._reset_ui_disappear_stuck()
                mini_map = self.ctx.world_patrol_service.cut_mini_map(self.last_screenshot)
                if mini_map.play_mask_found:
                    return self.round_success(status=Lng.STATUS_K_7BEF03E0F1)
            else:
                # ()
                result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-交互')
                if result.is_success:
                    self._reset_ui_disappear_stuck()
                    return self.round_success(status=result.status)

                mini_map = self.ctx.world_patrol_service.cut_mini_map(self.last_screenshot)
                if mini_map.play_mask_found:
                    self._reset_ui_disappear_stuck()
                    return self.round_success(status=Lng.STATUS_K_7BEF03E0F1)

                result = self._check_ui_disappear_stuck()
                if result is not None:
                    return result

        return self.round_wait(wait=self.ctx.battle_assistant_config.screenshot_interval)

    def _reset_ui_disappear_stuck(self) -> None:
        self.ui_disappear_start_time = 0

    def _check_ui_disappear_stuck(self) -> OperationRoundResult | None:
        if self.ui_disappear_start_time == 0:
            self.ui_disappear_start_time = self.last_screenshot_time

        stuck_seconds = self.last_screenshot_time - self.ui_disappear_start_time
        if stuck_seconds >= self.config.ui_disappear_seconds:
            return self.round_fail(status=self.STATUS_UI_DISAPPEARED)

        return self.round_wait(status=f'疑似界面消失 持续 {stuck_seconds:.2f} 秒')

    @node_from(from_name=Lng.UI_AUTO_BATTLE)
    @operation_node(Lng.OP_K_82A3087679)
    def after_auto_battle(self) -> OperationRoundResult:
        self.in_battle = False
        self.ctx.auto_battle_context.stop_auto_battle()
        time.sleep(5)  # See code.
        # ，
        if self.ctx.auto_battle_context.auto_op is not None:
            auto_battle_utils.switch_to_best_agent_for_moving(self.ctx)
        self.ctx.controller.turn_vertical_by_distance(300)

        # ，
        self.last_angle = None
        self.last_angle_diff_command = None

        return self.round_success()

    def handle_pause(self) -> None:
        if self.in_battle:
            self.ctx.auto_battle_context.stop_auto_battle()
        else:
            self.ctx.controller.stop_moving_forward()

    def handle_resume(self) -> None:
        if self.in_battle:
            self.ctx.auto_battle_context.start_auto_battle()

    def after_operation_done(self, result: OperationResult) -> None:
        ZOperation.after_operation_done(self, result)
        self.ctx.controller.stop_moving_forward()


def __debug(area_full_id: str, route_idx: int):
    ctx = ZContext()
    ctx.init()
    ctx.world_patrol_service.load_data()

    target_route: WorldPatrolRoute | None = None
    for area in ctx.world_patrol_service.area_list:
        if area.full_id != area_full_id:
            continue
        for route in ctx.world_patrol_service.get_world_patrol_routes_by_area(area):
            if route.idx == route_idx:
                target_route = route
                break

    if target_route is None:
        log.error(*log_nt('Specified route not found'))
        return

    op = WorldPatrolRunRoute(ctx, target_route)
    ctx.run_context.start_running()
    op.execute()
    ctx.run_context.stop_running()


if __name__ == '__main__':
    __debug('production_area_building_east_side', 1)

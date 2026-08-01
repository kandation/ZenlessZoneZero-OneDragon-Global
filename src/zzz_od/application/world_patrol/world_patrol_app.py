import time

from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import NotifyTiming, node_notify
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from zzz_od.application.world_patrol import world_patrol_const
from zzz_od.application.world_patrol.operation.world_patrol_run_route import (
    WorldPatrolRunRoute,
)
from zzz_od.application.world_patrol.world_patrol_config import WorldPatrolConfig
from zzz_od.application.world_patrol.world_patrol_route import WorldPatrolRoute
from zzz_od.application.world_patrol.world_patrol_route_list import RouteListType
from zzz_od.application.world_patrol.world_patrol_run_record import WorldPatrolRunRecord
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from one_dragon.i18n import Lng


class WorldPatrolApp(ZApplication):

    """世界巡逻:按路线自动跑图清怪、开传送点。无体力消耗,耗时较长。"""

    def __init__(self, ctx: ZContext):
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=world_patrol_const.APP_ID,
            op_name=world_patrol_const.APP_NAME,
        )

        self.config: WorldPatrolConfig = self.ctx.run_context.get_config(
            app_id=world_patrol_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        self.run_record: WorldPatrolRunRecord = self.ctx.run_context.get_run_record(
            app_id=world_patrol_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
        )

        self.route_list: list[WorldPatrolRoute] = []
        self.route_idx: int = 0

    @operation_node(Lng.OP_K_2CB472FF9C, is_start_node=True)
    def init_world_patrol(self) -> OperationRoundResult:
        self.ctx.auto_battle_context.init_auto_op(self.config.auto_battle)

        self.ctx.world_patrol_service.load_data()
        for area in self.ctx.world_patrol_service.area_list:
            self.route_list.extend(self.ctx.world_patrol_service.get_world_patrol_routes_by_area(area))

        if self.config.route_list != '':
            route_list_configs = self.ctx.world_patrol_service.get_world_patrol_route_lists()
            config = None
            for route_list_config in route_list_configs:
                if route_list_config.name == self.config.route_list:
                    config = route_list_config
                    break

            if config is not None:
                route_id_list = config.route_items.copy()
                if config.list_type == RouteListType.BLACKLIST:
                    self.route_list = [
                        route
                        for route in self.route_list
                        if route.full_id not in route_id_list
                    ]
                elif config.list_type == RouteListType.WHITELIST:
                    self.route_list = [
                        route
                        for route in self.route_list
                        if route.full_id in route_id_list
                    ]
        self.run_record.total_rounds = self.config.daily_loop_count
        self.run_record.set_routes_per_round(len(self.route_list))
        # ，
        self.run_record.current_round = self.run_record.completed_rounds + 1
        # ， finished
        self.run_record.reset_round_timing()
        if self.run_record.current_round > self.run_record.total_rounds:
            log.info(*log_pt("Today's clearing completed %(p0)s/%(p1)s rounds, no need to run more", self.run_record.completed_rounds, self.run_record.total_rounds))
        return self.round_success(status=f'加载路线 {len(self.route_list)}')

    @node_from(from_name=Lng.OP_K_2CB472FF9C)
    @operation_node(Lng.OP_K_3ADFBB06F2)
    def back_at_first(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_3ADFBB06F2)
    @operation_node(Lng.OP_K_5589803044)
    def goto_inter_knot(self) -> OperationRoundResult:
        # →
        result = self.round_by_find_area(self.last_screenshot, '大世界', '任务追踪')
        if result.is_success:
            return self.round_success(status=Lng.STATUS_K_DBA4D45A63)

        # See code.
        return self.round_by_goto_screen(screen_name='绳网', retry_wait=1)

    @node_from(from_name=Lng.OP_K_5589803044)
    @operation_node(Lng.OP_K_4E1018FBF4)
    def stop_tracking(self) -> OperationRoundResult:
        # "" →  →  →
        click_result = self.round_by_find_and_click_area(self.last_screenshot, '绳网', '按钮-停止追踪')
        if click_result.is_success:
            return click_result
        # """" →  →
        find_result = self.round_by_find_area(self.last_screenshot, '绳网', '按钮-追踪')
        if find_result.is_success:
            return self.round_success(status=Lng.STATUS_K_3794AF13EB)
        # （） → retry  →  →
        return self.round_retry(status=Lng.STATUS_K_BB6A15CEFC, wait=1)

    @node_from(from_name=Lng.OP_K_4E1018FBF4)
    @node_from(from_name=Lng.OP_K_4E1018FBF4, success=False)
    @operation_node(Lng.OP_K_AD849CB970)
    def back_after_stop_tracking(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_5589803044, status=Lng.STATUS_K_DBA4D45A63)
    @node_from(from_name=Lng.OP_K_AD849CB970)
    @node_from(from_name=Lng.OP_K_D72832D901, status=Lng.STATUS_K_7AD91BEA76)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_BB89510D08)
    def run_route(self) -> OperationRoundResult:
        # ，「」
        if self.run_record.current_round > self.run_record.total_rounds:
            return self.round_success(status=Lng.STATUS_K_169912E7B5)

        # ：
        if self.run_record.round_start_time is None:
            self.run_record.round_start_time = time.monotonic()
            log.info(*log_pt('Starting round %(p0)s/%(p1)s of grinding', self.run_record.current_round, self.run_record.total_rounds))

        if self.route_idx >= len(self.route_list):
            return self.round_success(status=Lng.STATUS_K_169912E7B5)

        route: WorldPatrolRoute = self.route_list[self.route_idx]
        if route.full_id in self.run_record.finished:
            self.route_idx += 1
            return self.round_wait(status=f'跳过已完成路线 {route.full_id}')

        def _is_stuck_over_limit_status(status: object) -> bool:
            return isinstance(status, str) and '重启当前路线' in status

        route_finished = False
        fail_status = None
        retry_times = self.config.route_retry_times  # See code.
        attempt_idx = 0  # ，0 ， 0

        while True:
            # ；，「」
            is_restarted = attempt_idx > 0 and self.config.route_retry_action == WorldPatrolConfig.ROUTE_RETRY_ACTION_SKIP
            op = WorldPatrolRunRoute(self.ctx, route, is_restarted=is_restarted)
            result = op.execute()

            if result.success:
                route_finished = True
                break

            if result.status == WorldPatrolRunRoute.STATUS_UI_DISAPPEARED:
                action = self.config.ui_disappear_action
                if action == WorldPatrolConfig.UI_DISAPPEAR_SILENT_FAIL:
                    log.warning(*log_pt('Round %(p0)s/%(p1)s task terminated due to silent failure from interface disappearance, route %(p2)s', self.run_record.current_round, self.run_record.total_rounds, route.full_id))
                    self._stop_route_actions()
                    return self.round_fail(status=f'{WorldPatrolRunRoute.STATUS_UI_DISAPPEARED} {route.full_id}')

                restart_result = self._restart_game_for_ui_disappeared()
                if restart_result.is_fail:
                    return restart_result

                if action == WorldPatrolConfig.UI_DISAPPEAR_RESTART_RETRY and attempt_idx < retry_times:
                    attempt_idx += 1
                    continue

                self.route_idx += 1
                if action == WorldPatrolConfig.UI_DISAPPEAR_RESTART_RETRY:
                    return self.round_wait(status=f'界面消失重试耗尽，已重开游戏并跳过路线 {route.full_id}')
                return self.round_wait(status=f'界面消失已重开游戏并跳过路线 {route.full_id}')

            if _is_stuck_over_limit_status(result.status):
                # 「」：，
                if attempt_idx < retry_times:
                    attempt_idx += 1
                    continue

                route_finished = False
                if attempt_idx > 0:
                    fail_status = f'重试 {attempt_idx} 次后仍卡住: {result.status}'
                else:
                    fail_status = result.status
                break

            fail_status = result.status
            break

        if route_finished:
            self.run_record.add_record(route.full_id)
            self.route_idx += 1
            return self.round_wait(status=f'完成路线 {route.full_id}')
        else:
            self.route_idx += 1
            return self.round_wait(status=f'路线失败 {fail_status} {route.full_id}')

    @node_from(from_name=Lng.OP_K_BB89510D08, status=Lng.STATUS_K_169912E7B5)
    @operation_node(Lng.OP_K_EA6A6C6422)
    def decide_next_round(self) -> OperationRoundResult:
        """
        Routing after completing one round:

        - Daily completed rounds already full → end directly, this round not counted
        - This round is last round → count into daily completed rounds then end
        - There is next round → count into daily completed rounds, then calculate waiting time based on configured interval
        """
        if self.run_record.current_round > self.run_record.total_rounds:
            log.info(*log_pt("Today's clearing completed %(p0)s/%(p1)s rounds, no need to run more", self.run_record.completed_rounds, self.run_record.total_rounds))
            return self.round_success(status=Lng.STATUS_K_7EDA596A82)

        # ，
        self.run_record.inc_completed_rounds()

        if self.run_record.current_round >= self.run_record.total_rounds:
            log.info(*log_pt('All clearing cycles completed, total %(p0)s rounds', self.run_record.total_rounds))
            return self.round_success(status=Lng.STATUS_K_7EDA596A82)

        loop_interval_seconds = self.config.loop_interval_seconds
        round_duration = time.monotonic() - self.run_record.round_start_time
        self.run_record.round_wait_seconds = max(0.0, loop_interval_seconds - round_duration)

        if self.run_record.round_wait_seconds > 0:
            log.info(*log_pt('Round %(p0)s/%(p1)s took %(p2)ss, minimum occupancy %(p3)ss, will wait %(p4)ss', self.run_record.current_round, self.run_record.total_rounds, round_duration, loop_interval_seconds, self.run_record.round_wait_seconds))
        return self.round_success(status=Lng.STATUS_K_253A52CB5A)

    @node_from(from_name=Lng.OP_K_EA6A6C6422, status=Lng.STATUS_K_253A52CB5A)
    @operation_node(Lng.OP_K_C83696E119)
    def goto_video_shop(self) -> OperationRoundResult:
        """Before waiting between rounds, leave the enemy refresh point and leave the exploration area to avoid monsters attacking us after they refresh."""
        op = BackToNormalWorld(self.ctx, ensure_normal_world=True)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_C83696E119)
    @operation_node(Lng.OP_K_6AD79824C7)
    def wait_between_rounds(self) -> OperationRoundResult:
        """Poll wait at 1-second granularity, using round_wait to respond promptly to pause/stop signals."""
        if self.run_record.round_wait_start_time is None:
            self.run_record.round_wait_start_time = time.monotonic()

        elapsed = time.monotonic() - self.run_record.round_wait_start_time
        if elapsed >= self.run_record.round_wait_seconds:
            return self.round_success(status=Lng.STATUS_K_5422EDB803)

        return self.round_wait(
            status=f'轮间等待中 {elapsed:.0f}/{self.run_record.round_wait_seconds:.0f}s',
            wait=min(1.0, self.run_record.round_wait_seconds - elapsed),
        )

    @node_from(from_name=Lng.OP_K_6AD79824C7, status=Lng.STATUS_K_5422EDB803)
    @operation_node(Lng.OP_K_D72832D901)
    def prepare_next_round(self) -> OperationRoundResult:
        """Cross-round reset: clear finished so all routes re-execute in next round, and reset this round's timing fields."""
        self.run_record.current_round += 1
        self.route_idx = 0
        self.run_record.reset_finished()
        self.run_record.reset_round_timing()
        return self.round_success(status=Lng.STATUS_K_7AD91BEA76)

    def _stop_route_actions(self) -> None:
        self.ctx.auto_battle_context.stop_auto_battle()
        self.ctx.controller.stop_moving_forward()

    def _restart_game_for_ui_disappeared(self) -> OperationRoundResult:
        if self.op_to_enter_game is None:
            return self.round_fail(status=Lng.STATUS_K_FAD49F7C54)

        self._stop_route_actions()
        self.ctx.controller.close_game()
        time.sleep(5)

        enter_result = self.op_to_enter_game.execute()
        if not enter_result.success:
            return self.round_fail(status=f'重开游戏失败 {enter_result.status}')

        return self.round_success(status=Lng.STATUS_K_1F0423571B)


def __debug():
    ctx = ZContext()
    ctx.init()

    app = WorldPatrolApp(ctx)
    app.execute()
    ctx.run_context.stop_running()


if __name__ == '__main__':
    __debug()

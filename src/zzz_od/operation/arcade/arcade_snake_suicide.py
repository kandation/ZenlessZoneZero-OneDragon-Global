from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.arcade.arcade_start_game import ArcadeStartGame
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class ArcadeSnakeSuicide(ZOperation):

    def __init__(self, ctx: ZContext, total_cnt: int):
        """
        Snake vs Snake suicide, used to complete weekly itinerary.
        After completing the specified number of times, return to the normal world.
        :param ctx:
        """
        ZOperation.__init__(self, ctx,
                            op_name=gt(Lng.OP_SNAKE_VS_SNAKE_SUICIDE)
                            )
        self.total_cnt: int = total_cnt  # See code.
        self.finish_cnt: int = 0  # See code.


    def handle_init(self):
        self.finish_cnt: int = 0  # See code.

    @operation_node(Lng.OP_ENTER_GAME)
    def start_game(self) -> OperationRoundResult:
        op = ArcadeStartGame(self.ctx, '蛇对蛇')
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_ENTER_GAME)
    @node_from(from_name=Lng.OP_K_2F188614EA, status=Lng.STATUS_K_A8D18D1D23)
    @operation_node(Lng.OP_K_B7B8AC1874, node_max_retry_times=20)
    def wait_game_load(self) -> OperationRoundResult:
        return self.round_by_find_area(self.last_screenshot, '电玩店', '蛇对蛇-加载完成', retry_wait=1)

    @node_from(from_name=Lng.OP_K_B7B8AC1874)
    @operation_node(Lng.OP_K_2F188614EA, node_max_retry_times=20)
    def click_empty(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '电玩店', '蛇对蛇-点击空白处继续')
        if result.is_success:
            self.finish_cnt += 1
            if self.finish_cnt >= self.total_cnt:
                return self.round_success()
            else:
                return self.round_by_find_and_click_area(self.last_screenshot, '电玩店', '蛇对蛇-点击空白处继续',
                                                         success_wait=3, retry_wait=1)

        self.ctx.controller.keyboard_controller.press('w', press_time=0.2)
        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_2F188614EA)
    @operation_node(Lng.OP_RETURN_TO_WORLD)
    def back_to_normal_world(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

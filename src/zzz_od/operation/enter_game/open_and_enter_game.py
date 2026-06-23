from one_dragon.base.operation.operation import Operation
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import node_notify, NotifyTiming
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.enter_game.auto_hdr import EnableAutoHDR, DisableAutoHDR
from zzz_od.operation.enter_game.open_game import OpenGame
from one_dragon.i18n import Lng


class OpenAndEnterGame(Operation):

    def __init__(self, ctx: ZContext):
        self.ctx: ZContext = ctx
        Operation.__init__(self, ctx, op_name=gt(Lng.OP_OPEN_AND_LOGIN_GAME),
                           need_check_game_win=False)

    @operation_node(Lng.OP_OPEN_GAME, is_start_node=True, screenshot_before_round=False)
    def open_game(self) -> OperationRoundResult:
        """
        Open the game.
        :return:
        """
        hdr_op = DisableAutoHDR(self.ctx)
        hdr_op.execute()
        op = OpenGame(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_OPEN_GAME)
    @operation_node(Lng.OP_K_EAF4789C80, node_max_retry_times=60, screenshot_before_round=False)
    def wait_game(self) -> OperationRoundResult:
        self.ctx.controller.init_game_win()
        if self.ctx.controller.is_game_window_ready:
            self.ctx.controller.active_window()
            hdr_op = EnableAutoHDR(self.ctx)
            hdr_op.execute()
            return self.round_success()
        else:
            return self.round_retry(wait=1)

    @node_from(from_name=Lng.OP_K_EAF4789C80)
    @node_notify(when=NotifyTiming.CURRENT_FAIL, detail=True)
    @operation_node(Lng.OP_ENTER_GAME)
    def enter_game(self) -> OperationRoundResult:
        from zzz_od.operation.enter_game.enter_game import EnterGame
        op = EnterGame(self.ctx)
        return self.round_by_op_result(op.execute())

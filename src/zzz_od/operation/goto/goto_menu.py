from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class GotoMenu(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        Must ensure that calling it in any situation navigates to the menu.
        :param ctx:
        """
        ZOperation.__init__(self, ctx, op_name=gt(Lng.OP_GO_TO_MENU))

    @operation_node(Lng.OP_K_0508FF47CA, is_start_node=True, node_max_retry_times=60)
    def check_screen_and_run(self) -> OperationRoundResult:

        result = self.round_by_goto_screen(screen=self.last_screenshot, screen_name='菜单', retry_wait=None)
        if result.is_success:
            return self.round_success(result.status)

        if (not result.is_fail  # fail
                and self.ctx.screen_loader.current_screen_name is not None  # See code.
        ):
            return self.round_wait(result.status, wait=1)

        # See code.
        op = BackToNormalWorld(self.ctx)
        op_result = op.execute()
        if op_result.success:
            return self.round_retry(op_result.status, wait=1)
        else:
            # See code.
            return self.round_fail(op_result.status)

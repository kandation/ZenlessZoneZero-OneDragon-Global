from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class HollowExitByMenu(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        Used when in the hollow and the backpack is displayed at the bottom right
        Will get stuck if there is a dialog
        :param ctx:
        """
        ZOperation.__init__(
            self, ctx,
            op_name=gt(Lng.GAME_LEAVE_HOLLOW, 'game')
        )

    @operation_node(Lng.OP_K_7D1C5A0DE3, is_start_node=True)
    def click_menu(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '零号空洞-事件', '放弃')
        if result.is_success:  # See code.
            return self.round_success()

        result = self.round_by_click_area('零号空洞-事件', '菜单')
        if result.is_success:
            return self.round_wait(wait=1)

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_7D1C5A0DE3)
    @operation_node(Lng.OP_K_D1B98DC95E)
    def click_leave(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-事件', '放弃',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_D1B98DC95E)
    @operation_node(Lng.OP_K_BC964B74DD)
    def confirm_leave(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-事件', '放弃-确认',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_BC964B74DD)
    @operation_node(Lng.OP_K_155149D24D, node_max_retry_times=20)
    def click_finish(self) -> OperationRoundResult:
        # See code.
        result = self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-事件', '通关-完成')
        if result.is_success:
            return self.round_wait(wait=1)

        result = self.round_by_find_area(self.last_screenshot, '零号空洞-入口', '街区')
        if result.is_success:  # See code.
            return self.round_success()

        return self.round_retry(wait=1)

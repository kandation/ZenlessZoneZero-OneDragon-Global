from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class ExitInBattle(ZOperation):

    def __init__(self, ctx: ZContext, wait_screen_name: str = None, wait_area_name: str = None):
        """
        在战斗画面 尝试退出
        :param ctx: 上下文
        """
        ZOperation.__init__(self, ctx, op_name=gt(Lng.OP_K_0555E9B198))

        self.wait_screen_name: str = wait_screen_name  # See code.
        self.wait_area_name: str = wait_area_name  # See code.

    @operation_node(Lng.OP_K_0508FF47CA, is_start_node=True, node_max_retry_times=10)
    def check_screen(self) -> OperationRoundResult:
        # []
        result = self.round_by_find_area(self.last_screenshot, '战斗-菜单', '按钮-退出战斗')
        if result.is_success:
            return self.round_success(wait=1)  # See code.
        result = self.round_by_click_area('战斗画面', '菜单')
        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_0508FF47CA)
    @operation_node(Lng.OP_K_2C2394DED2)
    def click_exit_battle(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '战斗-菜单', '按钮-退出战斗',
                                                 until_find_all=[('战斗-菜单', '按钮-退出战斗-确认')],
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_2C2394DED2)
    @operation_node(Lng.OP_K_6ED49836C2)
    def click_confirm(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(screen_name='战斗-菜单', area_name='按钮-退出战斗-确认',
                                                 until_not_find_all=[('战斗-菜单', '按钮-退出战斗-确认')],
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_6ED49836C2)
    @operation_node(Lng.OP_K_3B77CDD950, node_max_retry_times=60)
    def wait_at_last(self) -> OperationRoundResult:
        if self.wait_screen_name is None or self.wait_area_name is None:
            return self.round_success()
        return self.round_by_find_area(self.last_screenshot, self.wait_screen_name, self.wait_area_name,
                                       retry_wait=1)

from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class WaitNormalWorld(ZOperation):

    def __init__(self, ctx: ZContext, check_once: bool = False):
        """
        Wait for the overworld screen to load, with timeout setting.
        :param ctx:
        :param check_once: Only check once, return directly to the caller.
        """
        self.check_once = check_once
        ZOperation.__init__(self, ctx,
                            op_name=gt(Lng.OP_WAIT_FOR_WORLD_SCREEN)
                            )

    @operation_node(Lng.OP_K_0508FF47CA, is_start_node=True, node_max_retry_times=60)
    def check_screen(self) -> OperationRoundResult:
        """
        Identify the game screen
        :return:
        """
        # ：- / -
        world_screens = ['大世界-普通', '大世界-勘域']
        current = self.check_and_update_current_screen(
            self.last_screenshot,
            screen_name_list=world_screens,
        )
        if current in world_screens:
            return self.round_success(status=current)

        result = self.round_by_find_area_binary(self.last_screenshot, '大世界', '信息')
        if result.is_success:
            return self.round_success(result.status)

        result = self.round_by_find_area(self.last_screenshot, '大世界', '星期')
        if result.is_success:
            return self.round_success(result.status)

        # See code.
        if self.check_once:
            return self.round_fail('未到达大世界')

        return self.round_retry('未到达大世界', wait=1)

import time
from typing import List, Optional

from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import node_notify, NotifyTiming
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from zzz_od.application.redemption_code import redemption_code_const
from zzz_od.application.redemption_code.redemption_code_run_record import (
    RedemptionCodeRunRecord,
)
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from one_dragon.i18n import Lng


class RedemptionCodeApp(ZApplication):

    """兑换码:逐个输入并领取兑换码奖励。无消耗。"""

    def __init__(self, ctx: ZContext):
        """
        Redemption code redemption
        """
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=redemption_code_const.APP_ID,
            op_name=redemption_code_const.APP_NAME,
        )
        self.run_record: Optional[RedemptionCodeRunRecord] = self.ctx.run_context.get_run_record(
            app_id=redemption_code_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
        )

        self.unused_code_list: List[str] = []
        self.code_idx: int = 0  # See code.

    def handle_init(self) -> None:
        """
        Initialization before execution, implemented by subclasses
        Note that initialization should be comprehensive for easy reuse of a command
        """
        pass

    @operation_node(Lng.OP_K_7DAB17D544, is_start_node=True)
    def check_new_code(self) -> OperationRoundResult:
        self.unused_code_list = self.run_record.get_unused_code_list(self.run_record.get_current_dt())
        if len(self.unused_code_list) == 0:
            return self.round_success('无新的兑换码')
        else:
            return self.round_success('有新的兑换码')

    @node_from(from_name=Lng.OP_K_7DAB17D544, status=Lng.STATUS_K_50998F0296)
    @operation_node(Lng.OP_K_5BF7867E33)
    def open_menu(self) -> OperationRoundResult:
        return self.round_by_goto_screen(screen_name='菜单')

    @node_from(from_name=Lng.OP_K_5BF7867E33)
    @operation_node(Lng.OP_K_D308EC249F)
    def click_more(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('菜单', '底部列表')
        return self.round_by_ocr_and_click(self.last_screenshot, '更多', area=area,
                                           success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_D308EC249F)
    @operation_node(Lng.OP_K_058A3B0882)
    def click_code(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('菜单', '更多功能区域')
        self.code_idx = 0
        return self.round_by_ocr_and_click(self.last_screenshot, '兑换码', area=area,
                                           success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_058A3B0882)  # See code.
    @node_from(from_name=Lng.OP_K_81855C088A)  # See code.
    @operation_node(Lng.OP_K_02AD5A5CCC)
    def input_code(self) -> OperationRoundResult:
        if self.code_idx >= len(self.unused_code_list):
            return self.round_success('全部兑换完毕')

        self.round_by_click_area('菜单', '兑换码输入框')
        time.sleep(1)

        self.ctx.controller.keyboard_controller.keyboard.type(self.unused_code_list[self.code_idx])
        time.sleep(6)

        return self.round_by_find_and_click_area(self.last_screenshot, '菜单', '兑换码兑换',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_02AD5A5CCC, status=Lng.STATUS_K_578B1EA166)
    @node_notify(when=NotifyTiming.CURRENT_SUCCESS)
    @operation_node(Lng.OP_K_81855C088A)
    def confirm_code(self) -> OperationRoundResult:
        result = self.round_by_find_and_click_area(self.last_screenshot, '菜单', '兑换码兑换')
        if result.is_success:
            self.run_record.add_used_code(self.unused_code_list[self.code_idx])
            self.code_idx += 1
            return self.round_success(result.status, wait=1)

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_02AD5A5CCC, status=Lng.STATUS_K_62B340241A)
    @operation_node(Lng.OP_RETURN_TO_WORLD)
    def back(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.run_context.run_application(
        app_id=redemption_code_const.APP_ID,
        instance_idx=ctx.current_instance_idx,
        group_id=application_const.DEFAULT_GROUP_ID,
    )


if __name__ == '__main__':
    __debug()

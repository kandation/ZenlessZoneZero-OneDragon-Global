from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import node_notify, NotifyTiming
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from zzz_od.application.city_fund import city_fund_const
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.goto.goto_menu import GotoMenu
from one_dragon.i18n import Lng


class CityFundApp(ZApplication):

    """丽都城募:领取成长任务/等级回馈奖励(随版本周期开放,含每日刷新任务)。无消耗。"""

    def __init__(self, ctx: ZContext):
        """
        Claim the big battle pass
        """
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=city_fund_const.APP_ID,
            op_name=city_fund_const.APP_NAME,
        )

    @operation_node(Lng.OP_K_5BF7867E33, is_start_node=True)
    def open_menu(self) -> OperationRoundResult:
        op = GotoMenu(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_5BF7867E33)
    @operation_node(Lng.OP_K_28CA5DA865)
    def click_fund(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('菜单', '底部列表')
        return self.round_by_ocr_and_click(self.last_screenshot, '丽都城募', area=area,
                                           success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_28CA5DA865)
    @node_from(from_name=Lng.OP_K_6D50E4EF7C, status=Lng.STATUS_K_B32213191C)
    @operation_node(Lng.OP_K_6D50E4EF7C)
    def click_task(self) -> OperationRoundResult:
        result = self.round_by_find_and_click_area(self.last_screenshot, '丽都城募', '开启丽都城募')
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)

        result = self.round_by_find_and_click_area(self.last_screenshot, '丽都城募', '按钮-确认')
        if result.is_success:
            return self.round_success(status=result.status, wait=1)

        return self.round_by_find_and_click_area(self.last_screenshot, '丽都城募', '成长任务',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_6D50E4EF7C)
    @operation_node(Lng.OP_K_C7524D1B3A)
    def click_task_claim(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '丽都城募', '任务-全部领取',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_C7524D1B3A)
    @operation_node(Lng.OP_K_834E7351A5)
    def click_level(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '丽都城募', '等级回馈',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_834E7351A5)
    @node_notify(when=NotifyTiming.CURRENT_SUCCESS)
    @operation_node(Lng.OP_K_1889AB7A21)
    def click_level_claim(self) -> OperationRoundResult:
        # 2.6，，
        for screen_name, area_name in [
            ('丽都城募', '等级-全部领取'),
            ('丽都城募', '按钮-确认'),
        ]:
            result = self.round_by_find_and_click_area(self.last_screenshot, screen_name, area_name, success_wait=1)
            if result.is_success:
                return self.round_retry(status=result.status, wait=1)

        return self.round_success()  # ，

    @node_from(from_name=Lng.OP_K_1889AB7A21)
    @node_from(from_name=Lng.OP_K_1889AB7A21, success=False)
    @operation_node(Lng.OP_RETURN_TO_WORLD)
    def back_to_world(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())


def __debug():
    ctx = ZContext()
    ctx.init()
    app = CityFundApp(ctx)
    app.execute()


if __name__ == '__main__':
    __debug()

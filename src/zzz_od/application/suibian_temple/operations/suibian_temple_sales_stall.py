from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class SuibianTempleSalesStall(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        Suibian Temple - Sales Stall

Must be called from Suibian Temple main screen. Returns to Suibian Temple main screen after completion.

Steps:
0. Go to Sales Stall screen
1. Click insufficient stock, cancel sale
2. Click 'Start Selling', if not found -> last step
3. Insufficient stock -> select a new product
4. Sufficient stock -> start selling, returns to Sales Stall screen
5. No new product -> last step
6. Return to Suibian Temple

Args:
    ctx: context
        """
        ZOperation.__init__(
            self, ctx,
            op_name=f'{gt(Lng.GAME_K_4FF67D888A, "game")} {gt(Lng.GAME_K_CEE6C599FD, "game")}'
        )

    @operation_node(Lng.OP_K_2CB046F4F4, is_start_node=True)
    def goto_sales_stall(self) -> OperationRoundResult:
        current_screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-售卖铺'])
        if current_screen_name is not None:
            return self.round_success(status=current_screen_name)

        target_cn_list: list[str] = [
            '经营',
            '售卖',
        ]
        ignore_cn_list: list[str] = [
        ]
        result = self.round_by_ocr_and_click_by_priority(target_cn_list, ignore_cn_list=ignore_cn_list)
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)

        return self.round_retry(status=Lng.STATUS_K_5D77797D30, wait=1)

    @node_from(from_name=Lng.OP_K_2CB046F4F4)
    @operation_node(Lng.OP_K_5745DF1E60)
    def choose_another_bangboo(self) -> OperationRoundResult:
        # See code.
        self.round_by_click_area(
            '随便观-售卖铺', '区域-选择邦布',
            success_wait=1, retry_wait=1
        )

        self.round_by_click_area(
            "随便观-售卖铺", "区域-第二只邦布",
            success_wait=1, retry_wait=1
        )

        self.round_by_click_area(
            "随便观-售卖铺", "按钮-确认派驻",
            success_wait=1, retry_wait=1
        )

        return self.round_success()

    @node_from(from_name=Lng.OP_K_5745DF1E60)
    @node_from(from_name=Lng.OP_K_3CAF8C819C)
    @operation_node(Lng.OP_K_CEA696646B, node_max_retry_times=2)
    def choose_shelf_with_not_enough(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '库存不足',
        ]
        ignore_cn_list: list[str] = [
        ]
        return self.round_by_ocr_and_click_by_priority(
            target_cn_list=target_cn_list,
            ignore_cn_list=ignore_cn_list,
            success_wait=1,
            retry_wait=0.3,
        )

    @node_from(from_name=Lng.OP_K_CEA696646B)
    @operation_node(Lng.OP_K_F91C4F940F)
    def cancel_selling(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '取消售卖',
        ]
        ignore_cn_list: list[str] = [
        ]
        return self.round_by_ocr_and_click_by_priority(
            target_cn_list=target_cn_list,
            ignore_cn_list=ignore_cn_list,
            success_wait=1,
            retry_wait=0.5,
        )

    @node_from(from_name=Lng.OP_K_F91C4F940F)
    @operation_node(Lng.OP_K_3CAF8C819C)
    def back_from_cancel_selling(self) -> OperationRoundResult:
        current_screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-售卖铺'])
        if current_screen_name is not None:
            return self.round_success(status=current_screen_name)

        result = self.round_by_click_area("随便观-售卖铺", "按钮-返回")
        return self.round_retry(status=result.status, wait=1)

    @node_from(from_name=Lng.OP_K_CEA696646B, success=False)
    @node_from(from_name=Lng.OP_K_39273D6289)
    @operation_node(Lng.OP_K_7B684E4F56, node_max_retry_times=2)
    def click_choose_shelf_sell(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '开始售卖',
            '售卖铺',
        ]
        ignore_cn_list: list[str] = [
            '售卖铺',
        ]
        return self.round_by_ocr_and_click_by_priority(
            target_cn_list=target_cn_list,
            ignore_cn_list=ignore_cn_list,
            success_wait=1,
            retry_wait=0.3,
        )

    @node_from(from_name=Lng.OP_K_7B684E4F56)
    @operation_node(Lng.OP_K_43D1E28AE3)
    def choose_item(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            "库存不足",
        ]
        result = self.round_by_ocr_and_click_by_priority(target_cn_list)
        if result.is_success:
            # See code.
            return self.round_success(status=result.status)
        else:
            return self.round_success(status=Lng.STATUS_K_77D0F92D6F)

    @node_from(from_name=Lng.OP_K_43D1E28AE3)
    @operation_node(Lng.OP_K_39273D6289)
    def click_start_selling(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '开始售卖',
        ]
        return self.round_by_ocr_and_click_by_priority(target_cn_list, success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_7B684E4F56, success=False)
    @node_from(from_name=Lng.OP_K_43D1E28AE3, status=Lng.STATUS_K_D10BFF45E6)
    @node_from(from_name=Lng.OP_K_43D1E28AE3, success=False)
    @operation_node(Lng.OP_K_A4C6E4E021)
    def back_to_entry(self) -> OperationRoundResult:
        current_screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-入口'])
        if current_screen_name is not None:
            return self.round_success()

        result = self.round_by_find_and_click_area(self.last_screenshot, '菜单', '返回')
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)
        else:
            return self.round_retry(status=result.status, wait=1)


def __debug():
    ctx = ZContext()
    ctx.init_by_config()
    ctx.init_ocr()
    ctx.run_context.start_running()
    ctx.run_context.current_instance_idx = ctx.current_instance_idx
    ctx.run_context.current_app_id = 'suibian_temple'
    ctx.run_context.current_group_id = 'one_dragon'
    op = SuibianTempleSalesStall(ctx)
    op.execute()


if __name__ == '__main__':
    __debug()

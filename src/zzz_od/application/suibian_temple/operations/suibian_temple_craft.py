from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.application.suibian_temple.operations.suibian_temple_craft_dispatch import SuibianTempleCraftDispatch
from zzz_od.application.suibian_temple.suibian_temple_config import SuibianTempleConfig
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class SuibianTempleCraft(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        Suibian Temple - Craft

Must be called from Suibian Temple main screen. Returns to Suibian Temple main screen after completion.

Steps:
0. Navigate to the crafting table screen (visible 'Start Crafting')
1. Click 'Start Crafting', if not found -> last step
2. Insufficient materials -> select a new product
3. No new product -> last step
4. Craft
5. Return to Suibian Temple
Args:
    ctx: context
        """
        ZOperation.__init__(
            self, ctx, op_name=f"{gt(Lng.GAME_K_4FF67D888A, 'game')} {gt(Lng.GAME_K_184219E01B, 'game')}"
        )
        self.config: SuibianTempleConfig = self.ctx.run_context.get_config(
            app_id="suibian_temple",
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        self.last_item_list: list[str] = []  # See code.
        self.chosen_item_list: list[str] = []  # See code.
        self.scroll_after_choose: bool = False  # See code.
        self.drag_times: int = 0  # See code.

    @operation_node(Lng.OP_K_408354A6FA, is_start_node=True)
    def goto_craft(self) -> OperationRoundResult:
        current_screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-制造坊'])
        if current_screen_name is not None:
            return self.round_success(status=current_screen_name)

        target_cn_list: list[str] = [
            '经营',
            '制造',
        ]
        ignore_cn_list: list[str] = [
        ]
        result = self.round_by_ocr_and_click_by_priority(target_cn_list, ignore_cn_list=ignore_cn_list)
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)

        return self.round_retry(status=Lng.STATUS_K_5D77797D30, wait=1)

    @node_from(from_name=Lng.OP_K_408354A6FA)
    @node_from(from_name=Lng.OP_K_C102373506, status=Lng.STATUS_K_F2FD35488E)
    @operation_node(Lng.OP_K_43D58D07D4)
    def click_lets_go(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '开工',
            '开物',
            '制造暂停',
        ]
        ignore_cn_list: list[str] = [
            "开物",
        ]
        self.drag_times = 0
        return self.round_by_ocr_and_click_by_priority(
            target_cn_list=target_cn_list, ignore_cn_list=ignore_cn_list,
            success_wait=1, retry_wait=0.5)

    @node_from(from_name=Lng.OP_K_43D58D07D4)
    @operation_node(Lng.OP_K_C102373506)
    def craft_dispatch(self) -> OperationRoundResult:
        op = SuibianTempleCraftDispatch(
            self.ctx,
            from_craft=True,
            chosen_item_list=self.chosen_item_list,
        )
        op_result = op.execute()
        if op_result.success and op_result.data == True:
            return self.round_success(status=Lng.STATUS_K_F2FD35488E)
        else:
            return self.round_success(status=Lng.STATUS_K_99DEC2F80E)

    @node_from(from_name=Lng.OP_K_43D58D07D4, success=False)
    @node_from(from_name=Lng.OP_K_C102373506, status=Lng.STATUS_K_99DEC2F80E)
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
    op = SuibianTempleCraft(ctx)
    op.execute()


if __name__ == '__main__':
    __debug()

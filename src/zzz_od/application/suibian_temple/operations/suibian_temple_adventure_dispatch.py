from enum import StrEnum

from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class SuibianTempleAdventureDispatchDuration(StrEnum):

    MIN_3 = '3分钟'
    MIN_15 = '15分钟'
    HOUR_1 = '1小时'
    HOUR_2 = '2小时'
    HOUR_6 = '6小时'
    HOUR_12 = '12小时'
    HOUR_20 = '20小时'


class SuibianTempleAdventureDispatch(ZOperation):

    """
    随便观-游历派遣
    已经选择了副本之后使用

    1. 选择时间
    2. 自动选择邦布
    3. 派遣

    """

    STATUS_CANT_DISPATCH: str = '无法完成派遣'

    def __init__(self, ctx: ZContext, duration: SuibianTempleAdventureDispatchDuration):
        ZOperation.__init__(self, ctx, op_name=gt(Lng.GAME_K_516B6B4606, 'game'))

        self.duration: SuibianTempleAdventureDispatchDuration = duration
        self.chosen_duration: bool = False

    @operation_node(Lng.OP_K_02E91DED2D, is_start_node=True)
    def check_screen(self) -> OperationRoundResult:
        screen = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-游历'])
        if screen is None:
            return self.round_retry(status=Lng.STATUS_K_5D77797D30, wait=1)
        else:
            return self.round_success()

    @node_from(from_name=Lng.OP_K_02E91DED2D)
    @operation_node(Lng.OP_K_E018FADE89)
    def choose_period(self) -> OperationRoundResult:
        target_word_list = []
        ignore_word_list = []
        if not self.chosen_duration:
            target_word_list.append(str(self.duration))
            for i in SuibianTempleAdventureDispatchDuration:
                if i != self.duration:
                    target_word_list.append(str(i))
                    ignore_word_list.append(str(i))

        target_word_list.append('确认')

        result = self.round_by_ocr_and_click_by_priority(
            target_cn_list=target_word_list,
            ignore_cn_list=ignore_word_list,
            area=self.ctx.screen_loader.get_area('随便观-游历', '弹窗-游历时间选择')
        )
        if result.is_success:
            if result.status == '确认':
                return self.round_success(status=result.status, wait=1)
            else:
                self.chosen_duration = True

            return self.round_wait(status=result.status, wait=1)

        result = self.round_by_ocr(
            screen=self.last_screenshot,
            target_cn='提前收获',
        )
        if result.is_success:
            return self.round_success(status=result.status, wait=1)

        # See code.
        self.round_by_click_area('随便观-游历', '按钮-选择时间')
        return self.round_retry(status=Lng.STATUS_K_078C9000C9, wait=2)

    @node_from(from_name=Lng.OP_K_E018FADE89, status=Lng.OP_CONFIRM)
    @operation_node(Lng.OP_K_12536AE0C5, node_max_retry_times=1)
    def choose_period_confirm_dialog(self) -> OperationRoundResult:
        target_word_list = [
            '确认'
        ]
        return self.round_by_ocr_and_click_by_priority(
            target_cn_list=target_word_list,
            success_wait=1,
            retry_wait=0.3,
        )

    @node_from(from_name=Lng.OP_K_12536AE0C5)
    @node_from(from_name=Lng.OP_K_12536AE0C5, success=False)
    @operation_node(Lng.OP_K_AA7CFD746E)
    def click_auto_choose(self) -> OperationRoundResult:
        # issue 1179
        return self.round_by_click_area(screen_name='随便观-游历', area_name='按钮-自动选择邦布',
                                        success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_AA7CFD746E)
    @operation_node(Lng.OP_K_1809FAAEDF)
    def click_dispatch(self) -> OperationRoundResult:
        target_word_list = [
            '邦布电量不足',
            '派遣',
            '可派遣小队',
        ]
        ignore_word_list = [
            '可派遣小队',
        ]
        return self.round_by_ocr_and_click_by_priority(
            target_cn_list=target_word_list,
            ignore_cn_list=ignore_word_list,
            success_wait=1,
            retry_wait=1,
        )

    @node_from(from_name=Lng.OP_K_1809FAAEDF, status=Lng.STATUS_K_91B6D1BFE6)
    @operation_node(Lng.OP_K_BFE4D8D69E, node_max_retry_times=1)
    def click_dispatch_confirm_dialog(self) -> OperationRoundResult:
        target_word_list = [
            '确认'
        ]
        return self.round_by_ocr_and_click_by_priority(
            target_cn_list=target_word_list,
            success_wait=1,
            retry_wait=0.3,
        )

    @node_from(from_name=Lng.OP_K_E018FADE89, status=Lng.STATUS_K_EE41363FF0)
    @operation_node(Lng.OP_K_653EEFEB79)
    def already_dispatch(self) -> OperationRoundResult:
        return self.round_success(status=Lng.OP_K_653EEFEB79)

    @node_from(from_name=Lng.OP_K_1809FAAEDF, status=Lng.STATUS_K_D142962CD9)
    @node_from(from_name=Lng.OP_K_BFE4D8D69E, status=Lng.OP_CONFIRM)
    @operation_node(Lng.OP_K_A42670BA6B)
    def cant_dispatch(self) -> OperationRoundResult:
        return self.round_success(status=SuibianTempleAdventureDispatch.STATUS_CANT_DISPATCH)

    @node_from(from_name=Lng.OP_K_BFE4D8D69E, success=False)  # See code.
    @operation_node(Lng.OP_K_E5E24DD167)
    def dispatch_success(self) -> OperationRoundResult:
        return self.round_success(status=Lng.OP_K_E5E24DD167)


def __debug() -> None:
    ctx = ZContext()
    ctx.init_by_config()
    ctx.init_ocr()
    ctx.run_context.start_running()

    op = SuibianTempleAdventureDispatch(ctx, SuibianTempleAdventureDispatchDuration.HOUR_20)
    op.execute()
    ctx.run_context.stop_running()
    ctx.after_app_shutdown()


if __name__ == '__main__':
    __debug()

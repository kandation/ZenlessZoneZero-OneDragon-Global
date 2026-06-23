from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class SuibianTempleAutoManage(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        Suibian Temple - Auto Manage

        Must be called from Suibian Temple main interface or with auto manage interface open, returns to Suibian Temple main interface after completion

        Args:
            ctx: context
        """
        ZOperation.__init__(self, ctx,
                            op_name=f'{gt(Lng.GAME_K_4FF67D888A, "game")} {gt(Lng.GAME_K_2D8662F77A, "game")}')

    @operation_node(Lng.OP_K_6D8C409652, is_start_node=True)
    def check_and_stop_hosting(self) -> OperationRoundResult:
        target_cn_list = [
            '停止托管',
            '开始托管',
            '领取收益',
            '确认',
            '获得奖励',
            '托管中',
            '自动托管中',
            '可关闭自动托管进行手动操作',
            '经营方针',
            '经营',
        ]
        ignore_cn_list = ['自动托管中', '可关闭自动托管进行手动操作', '经营']
        area = self.ctx.screen_loader.get_area('随便观-入口', '区域-左半屏')
        result = self.round_by_ocr_and_click_by_priority(target_cn_list, ignore_cn_list=ignore_cn_list, area=area)
        if result.is_success:
            if result.status == '停止托管':
                return self.round_wait(status='点击停止', wait=1)
            elif result.status == '开始托管':
                return self.round_success(status=Lng.STATUS_K_C878090B10)
            elif result.status in ['领取收益', '确认', '获得奖励']:
                return self.round_wait(status=result.status, wait=1)
            elif result.status == '托管中' or result.status == '经营方针':
                return self.round_wait(status='点击进入托管详情', wait=1)
        return self.round_retry(status=Lng.STATUS_K_D5DC341ADC, wait=1)

    @node_from(from_name=Lng.OP_K_6D8C409652, status=Lng.STATUS_K_C878090B10)
    @operation_node(Lng.OP_K_A4C6E4E021)
    def back_to_entry(self) -> OperationRoundResult:
        current_screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-入口'])
        if current_screen_name is not None:
            return self.round_success()

        target_cn_list = [
            '确认'
        ]
        result = self.round_by_ocr_and_click_by_priority(target_cn_list)
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)

        result = self.round_by_find_and_click_area(self.last_screenshot, '菜单', '返回')
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)
        else:
            return self.round_retry(status=result.status, wait=1)


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.run_context.start_running()
    ctx.run_context.current_instance_idx = ctx.current_instance_idx
    ctx.run_context.current_app_id = 'suibian_temple'
    ctx.run_context.current_group_id = 'one_dragon'

    op = SuibianTempleAutoManage(ctx)
    op.execute()


if __name__ == '__main__':
    __debug()

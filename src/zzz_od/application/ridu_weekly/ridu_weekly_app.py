from cv2.typing import MatLike

from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import node_notify, NotifyTiming
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from zzz_od.application.ridu_weekly import ridu_weekly_const
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from one_dragon.i18n import Lng


class RiduWeeklyApp(ZApplication):

    """丽都周纪:领取周纪的积分/奖励。周限、无体力消耗。"""

    def __init__(self, ctx: ZContext):
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=ridu_weekly_const.APP_ID,
            op_name=ridu_weekly_const.APP_NAME,
        )

    @operation_node(Lng.OP_RETURN_TO_WORLD, is_start_node=True)
    def back_at_first(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_RETURN_TO_WORLD)
    @operation_node(Lng.OP_K_943E6D3324)
    def choose_daily(self) -> OperationRoundResult:
        return self.round_by_goto_screen(screen_name='快捷手册-日常')

    @node_from(from_name=Lng.OP_K_943E6D3324)
    @operation_node(Lng.OP_K_749395B4D0)
    def click_schedule(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '丽都周纪', '丽都周纪',
                                                 success_wait=2, retry_wait=1)

    @node_from(from_name=Lng.OP_K_749395B4D0)
    @operation_node(Lng.OP_K_D89666E308)
    def claim_score(self, screen: MatLike = None) -> OperationRoundResult:
        if screen is None:
            screen = self.last_screenshot

        for i in range(3):
            area = self.ctx.screen_loader.get_area('丽都周纪', f'积分行-{i+1}')

            result = self.round_by_ocr_and_click(screen, '100', area=area,
                                                 lcs_percent=1,
                                                 color_range=[(250, 250, 250), (255, 255, 255)])

            if result.is_success:
                return self.round_wait(result.status, wait=0.5)

        return self.round_retry(result.status, wait=0.5)

    @node_from(from_name=Lng.OP_K_D89666E308, success=False)  # 100
    @node_notify(when=NotifyTiming.CURRENT_DONE)
    @operation_node(Lng.OP_K_BAA6129CA7)
    def confirm_schedule(self) -> OperationRoundResult:
        return self.round_by_click_area('丽都周纪', '领取奖励',
                                        success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_BAA6129CA7)
    @operation_node(Lng.OP_K_728FF4FC2F)
    def finish(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())


def __debug():
    ctx = ZContext()
    ctx.init_by_config()
    app = RiduWeeklyApp(ctx)
    app.execute()


if __name__ == '__main__':
    __debug()

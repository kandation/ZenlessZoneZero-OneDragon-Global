from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_utils import log
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.enter_game.enter_game import EnterGame
from zzz_od.operation.zzz_operation import ZOperation


class SwitchAccount(ZOperation):

    def __init__(self, ctx: ZContext):
        self.ctx: ZContext = ctx
        ZOperation.__init__(self, ctx, op_name=gt(Lng.OP_SWITCH_ACCOUNT))

    @operation_node(Lng.OP_K_5BF7867E33, is_start_node=True)
    def open_menu(self) -> OperationRoundResult:
        if not self.ctx.game_account_config.has_login_info:
            log.warning('多账户切换未配置完整登录信息，后续登录可能失败')
        return self.round_by_goto_screen(screen_name='菜单')

    @node_from(from_name=Lng.OP_K_5BF7867E33)
    @operation_node(Lng.OP_K_D308EC249F)
    def click_more(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('菜单', '底部列表')
        return self.round_by_ocr_and_click(self.last_screenshot, Lng.OCR_MORE, area=area,
                                           success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_D308EC249F)
    @operation_node(Lng.OP_K_FDA947AE04)
    def more_click_logout(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('菜单', '更多功能区域')
        return self.round_by_ocr_and_click(self.last_screenshot, Lng.OCR_LOG_OUT, area=area,
                                           success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_FDA947AE04)
    @operation_node(Lng.OP_K_FF3D400D56)
    def more_logout_confirm(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '菜单', '更多登出确认',
                                                 success_wait=10, retry_wait=1)

    @node_from(from_name=Lng.OP_K_FF3D400D56)
    @operation_node(Lng.OP_K_BD846A5596, node_max_retry_times=20)
    def wait_switch_can_click(self) -> OperationRoundResult:
        # See code.
        result = self.round_by_find_area(self.last_screenshot, '打开游戏', '点击进入游戏',
                                         retry_wait=1)
        # B
        if not result.is_success:
            result = self.round_by_find_area(self.last_screenshot, '打开游戏', 'B服新-登录记录',
                                             retry_wait=1)
        return result

    @node_from(from_name=Lng.OP_K_BD846A5596)
    @operation_node(Lng.OP_ENTER_GAME)
    def enter_game(self) -> OperationRoundResult:
        op = EnterGame(self.ctx, switch=True)
        return self.round_by_op_result(op.execute())


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.run_context.start_running()
    op = SwitchAccount(ctx)
    op.execute()


if __name__ == '__main__':
    __debug()

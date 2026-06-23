from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class OpenCompendium(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        Open the quick compendium
        Uses open menu, which includes returning to the main world
        """
        ZOperation.__init__(
            self,
            ctx=ctx,
            op_name=gt(Lng.OP_OPEN_QUICK_MANUAL),
        )

    @operation_node(Lng.OP_K_5BF7867E33, is_start_node=True)
    def open_menu(self) -> OperationRoundResult:
        return self.round_by_goto_screen(screen_name='菜单')

    @node_from(from_name=Lng.OP_K_5BF7867E33)
    @operation_node(Lng.OP_K_D308EC249F)
    def click_more(self) -> OperationRoundResult:
        """
        Click more
        """
        area = self.ctx.screen_loader.get_area('菜单', '底部列表')
        return self.round_by_ocr_and_click(self.last_screenshot, '快捷手册', area=area,
                                           success_wait=1, retry_wait=1)

from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class RemoveCorruption(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        :param ctx:
        """
        ZOperation.__init__(
            self, ctx,
            op_name=gt(Lng.OP_CLEAR_EROSION_SYMPTOMS, 'game')
        )

    @operation_node(Lng.UI_SELECT, is_start_node=True)
    def choose_one(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('零号空洞-事件', '底部-清除列表')
        return self.round_by_ocr_and_click(self.last_screenshot, '清除', area=area,
                                           color_range=[(240, 240, 240), (255, 255, 255)],
                                           crop_first=False,
                                           success_wait=1, retry_wait=1)

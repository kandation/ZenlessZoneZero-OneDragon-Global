from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.compendium.compendium_choose_category import (
    CompendiumChooseCategory,
)
from zzz_od.operation.compendium.compendium_choose_mission_type import (
    CompendiumChooseMissionType,
)
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class TransportByCompendium(ZOperation):

    def __init__(self, ctx: ZContext, tab_name: str, category_name: str, mission_type_name: str | None = None):
        """
        使用快捷手册传送 最后不会等待加载完毕
        :param ctx:
        """
        ZOperation.__init__(
            self, ctx,
            op_name='{} {} {}-{}-{}'.format(
                gt(Lng.OP_TELEPORT),
                gt(Lng.UI_K_F9AC8D4741, 'game'),
                gt(tab_name, 'game'), gt(category_name, 'game'), gt(mission_type_name or '', 'game')
            )
        )

        self.tab_name: str = tab_name
        self.category_name: str = category_name
        self.mission_type_name: str | None = mission_type_name

        if self.mission_type_name == '自定义模板':  # See code.
            self.mission_type_name = '基础材料'

    @operation_node(Lng.OP_RETURN_TO_WORLD, is_start_node=True)
    def back_to_world(self) -> OperationRoundResult:
        # See code.
        op = BackToNormalWorld(self.ctx, ensure_normal_world=True)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_RETURN_TO_WORLD)
    @operation_node(Lng.UI_K_F9AC8D4741)
    def choose_tab(self) -> OperationRoundResult:
        return self.round_by_goto_screen(screen_name=f'快捷手册-{self.tab_name}')

    @node_from(from_name=Lng.UI_K_F9AC8D4741)
    @operation_node(Lng.OP_SELECT_CATEGORY)
    def choose_category(self) -> OperationRoundResult:
        op = CompendiumChooseCategory(self.ctx, self.category_name)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_SELECT_CATEGORY)
    @operation_node(Lng.OP_K_9E7448A02E)
    def choose_mission_type(self) -> OperationRoundResult:
        mission_type = self.ctx.compendium_service.get_mission_type_data(
            self.tab_name, self.category_name, self.mission_type_name or ''
        )

        if mission_type:
            op = CompendiumChooseMissionType(self.ctx, mission_type)
            return self.round_by_op_result(op.execute())

        return self.round_success(status=Lng.STATUS_K_B7EA7A6A81)

def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.init_ocr()
    ctx.run_context.start_running()
    op = TransportByCompendium(ctx, '训练', '区域巡防', '疯子与追随者')
    op.execute()


if __name__ == '__main__':
    __debug()

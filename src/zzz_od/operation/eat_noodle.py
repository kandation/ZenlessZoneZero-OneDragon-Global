import time

from one_dragon.base.geometry.point import Point
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.transport import Transport
from zzz_od.operation.wait_normal_world import WaitNormalWorld
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class EatNoodle(ZOperation):

    def __init__(self, ctx: ZContext, noodle_name: str):
        """
        吃一碗拉面
        :param ctx:
        """
        ZOperation.__init__(self, ctx,
                            op_name='%s %s' % (gt(Lng.OP_EAT_RAMEN), gt(noodle_name, 'game'))
                            )
        self.noodle_name: str = noodle_name

    def handle_init(self):
        pass

    @operation_node(Lng.OP_TELEPORT, is_start_node=True)
    def transport(self) -> OperationRoundResult:
        op = Transport(self.ctx, '六分街', '拉面店')
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_TELEPORT)
    @operation_node(Lng.OP_K_644A689EC8)
    def wait_world(self) -> OperationRoundResult:
        op = WaitNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_644A689EC8)
    @operation_node(Lng.OP_K_FD8EA6ACC4)
    def move_and_interact(self) -> OperationRoundResult:
        self.ctx.controller.move_w(press=True, press_time=1, release=True)
        time.sleep(1)

        self.ctx.controller.interact(press=True, press_time=0.2, release=True)

        return self.round_success()

    @node_from(from_name=Lng.OP_K_FD8EA6ACC4)
    @operation_node(Lng.OP_K_A2816CC4A2, node_max_retry_times=10)
    def wait_noodle_shop(self) -> OperationRoundResult:
        # ，，，，success_wait
        return self.round_by_find_area(self.last_screenshot, '菜单', '返回',
                                       success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_A2816CC4A2)
    @operation_node(Lng.OP_K_EDA26D7514)
    def choose_noodle(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('拉面店', '拉面列表')

        result = self.round_by_ocr_and_click(self.last_screenshot, self.noodle_name, area=area)
        if result.is_success:
            return self.round_success(result.status, wait=1)

        start_point = area.center
        end_point = start_point + Point(-100, 0)
        self.ctx.controller.drag_to(start=start_point, end=end_point)
        return self.round_retry(result.status, wait=0.5)

    @node_from(from_name=Lng.OP_K_EDA26D7514)
    @operation_node(Lng.OP_K_8C4B899DD6)
    def click_order(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '拉面店', '点单',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_8C4B899DD6)
    @operation_node(Lng.OP_K_9650794BA8)
    def confirm_after_order(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '拉面店', '点单确认',
                                                 success_wait=0.5, retry_wait=1)

    @node_from(from_name=Lng.OP_K_9650794BA8)
    @operation_node(Lng.OP_K_4C0EBC2151)
    def skip_after_order(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '拉面店', '效果确认')
        if result.is_success:
            return self.round_success(result.status, wait=1)

        # See code.
        # , ,
        result = self.round_by_find_area(self.last_screenshot, '咖啡店', '点单后跳过')
        if result.is_success:
            area = self.ctx.screen_loader.get_area('咖啡店', '点单后跳过')
            self.ctx.controller.drag_to(start=area.left_top, end=area.center, duration=0.2)
            self.ctx.controller.click()
            return self.round_success(result.status, wait=1)

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_4C0EBC2151)
    @operation_node(Lng.OP_K_AB97F6BAAB)
    def effect_after_order(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '拉面店', '效果确认',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_AB97F6BAAB)
    @operation_node(Lng.OP_RETURN_TO_WORLD)
    def back_to_normal_world(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

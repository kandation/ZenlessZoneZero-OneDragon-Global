import time

from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.transport import Transport
from zzz_od.operation.wait_normal_world import WaitNormalWorld
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class ArcadeStartGame(ZOperation):

    def __init__(self, ctx: ZContext, game_name: str):
        """
        电玩店里开始一局游戏
        :param ctx:
        """
        ZOperation.__init__(self, ctx,
                            op_name='%s %s' % (gt(Lng.OP_START_ARCADE_GAME), gt(game_name, 'game'))
                            )
        self.game_name: str = game_name  # See code.


    def handle_init(self):
        pass

    @operation_node(Lng.OP_TELEPORT, is_start_node=True)
    def transport(self) -> OperationRoundResult:
        op = Transport(self.ctx, '六分街', '电玩店')
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_TELEPORT)
    @operation_node(Lng.OP_K_644A689EC8)
    def wait_world(self) -> OperationRoundResult:
        op = WaitNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_644A689EC8)
    @operation_node(Lng.OP_K_FD8EA6ACC4)
    def move_and_interact(self) -> OperationRoundResult:
        self.ctx.controller.move_w(press=True, press_time=1.5, release=True)
        time.sleep(1)

        self.ctx.controller.interact(press=True, press_time=0.2, release=True)

        return self.round_success()

    @node_from(from_name=Lng.OP_K_FD8EA6ACC4)
    @operation_node(Lng.OP_K_B7B8AC1874, node_max_retry_times=10)
    def wait_noodle_shop(self) -> OperationRoundResult:
        # ，，，，success_wait
        return self.round_by_find_area(self.last_screenshot, '菜单', '返回',
                                       success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_B7B8AC1874)
    @operation_node(Lng.OP_K_A8F5C84641)
    def choose_mode(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('电玩店', '模式列表')
        return self.round_by_ocr_and_click(self.last_screenshot, '街机模式', area=area,
                                           success_wait=3, retry_wait=1)


    @node_from(from_name=Lng.OP_K_A8F5C84641)
    @operation_node(Lng.OP_K_FCD1BED87B)
    def choose_game(self) -> OperationRoundResult:
        area1 = self.ctx.screen_loader.get_area('电玩店', '游戏名称')
        result1 = self.round_by_ocr(self.last_screenshot, self.game_name, area=area1)

        if result1.is_success:
            return self.round_success(result1.status)

        self.round_by_click_area('电玩店', '下一个游戏')
        return self.round_retry(result1.status, wait=1)

    @node_from(from_name=Lng.OP_K_FCD1BED87B)
    @operation_node(Lng.OP_K_C5E1F01E3D)
    def click_choose(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '电玩店', '选择',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_C5E1F01E3D)
    @operation_node(Lng.OP_K_9769F62AFA)
    def click_start(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '电玩店', '开始游戏',
                                                 success_wait=1, retry_wait=1)

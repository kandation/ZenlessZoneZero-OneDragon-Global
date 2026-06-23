import time

from one_dragon.base.geometry.point import Point
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.choose_predefined_team import ChoosePredefinedTeam
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class EnterHddMission(ZOperation):

    def __init__(self, ctx: ZContext,
                 chapter: str,
                 mission_type: str,
                 mission_name: str,
                 predefined_team_idx: int = -1):
        """
        需要刚进来HDD画面时使用
        :param ctx:
        """
        ZOperation.__init__(self, ctx, op_name=gt(Lng.OP_ENTER_HDD_DUNGEON))

        self.chapter: str = chapter
        self.mission_type: str = mission_type
        self.mission_name: str = mission_name
        self.predefined_team_idx = predefined_team_idx  # -1

    def handle_init(self):
        pass

    @operation_node(Lng.OP_K_0CA66EA7BF, is_start_node=True)
    def choose_chapter(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('HDD', '章节列表')
        result = self.round_by_ocr_and_click(self.last_screenshot, self.chapter, area=area)
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)

        area = self.ctx.screen_loader.get_area('HDD', '章节显示')
        result = self.round_by_ocr(self.last_screenshot, self.chapter, area=area)
        if result.is_success:
            return self.round_success(status=result.status)

        # See code.
        result = self.round_by_find_area(self.last_screenshot, 'HDD', '下一步')
        if result.is_success:
            return self.round_success(status=result.status, wait=2)

        # See code.
        result = self.round_by_click_area('HDD', '章节显示')
        return self.round_retry(status=result.status, wait=1)

    @node_from(from_name=Lng.OP_K_0CA66EA7BF)
    @operation_node(Lng.OP_K_88A59948DD)
    def choose_mission_type(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('HDD', '委托区域')
        result = self.round_by_ocr_and_click(self.last_screenshot, self.mission_type, area=area)
        if result.is_success:
            return self.round_wait(status=result.status, wait=2)

        # See code.
        result = self.round_by_find_area(self.last_screenshot, 'HDD', '下一步')
        if result.is_success:  # ，
            return self.round_success(wait=2)

        return self.round_retry(wait=1)

    @node_from(from_name=Lng.OP_K_0CA66EA7BF, status=Lng.UI_K_38CE27D846)
    @node_from(from_name=Lng.OP_K_88A59948DD)
    @operation_node(Lng.OP_K_98C426B4C2, node_max_retry_times=10)  # See code.
    def choose_mission(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('HDD', '副本区域')
        result = self.round_by_ocr_and_click(self.last_screenshot, self.mission_name, area=area)
        if result.is_success:
            # See code.
            time.sleep(1)
            self.round_by_ocr_and_click(self.last_screenshot, self.mission_name, area=area)
            return self.round_success(wait=1)

        # See code.
        drag_from = area.center
        drag_to = drag_from + Point(0, -200)
        self.ctx.controller.drag_to(start=drag_from, end=drag_to)

        return self.round_retry(wait=1)

    @node_from(from_name=Lng.OP_K_98C426B4C2)
    @operation_node(Lng.UI_K_38CE27D846)
    def click_next(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, 'HDD', '下一步',
                                                 success_wait=2, retry_wait=1)

    @node_from(from_name=Lng.UI_K_38CE27D846)
    @operation_node(Lng.OP_SELECT_PREDEFINED_TEAM)
    def choose_predefined_team(self) -> OperationRoundResult:
        if self.predefined_team_idx == -1:
            return self.round_success('无需选择预备编队')
        else:
            op = ChoosePredefinedTeam(self.ctx, [self.predefined_team_idx])
            return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_SELECT_PREDEFINED_TEAM)
    @operation_node(Lng.OP_K_8CBF72FF61)
    def click_deploy(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, 'HDD', '出战',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_8CBF72FF61)
    @operation_node(Lng.OP_K_AF59F64B9B)
    def check_level(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, 'HDD', '确定并出战',
                                                 retry_wait=1)

    @node_from(from_name=Lng.OP_K_AF59F64B9B)
    @node_from(from_name=Lng.OP_K_AF59F64B9B, success=False)
    @operation_node(Lng.OP_K_3FBDECB52E)
    def finish(self) -> OperationRoundResult:
        return self.round_success()

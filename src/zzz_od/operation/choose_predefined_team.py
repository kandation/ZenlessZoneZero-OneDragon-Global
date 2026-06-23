import difflib
import time

from one_dragon.base.geometry.point import Point
from one_dragon.base.matcher.match_result import MatchResultList
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from zzz_od.screen_area.screen_normal_world import ScreenNormalWorldEnum
from one_dragon.i18n import Lng


class ChoosePredefinedTeam(ZOperation):

    TEAM_SCROLL_STEP: int = 4

    def __init__(self, ctx: ZContext, target_team_idx_list: list[int]):
        """
        在出战画面使用
        :param ctx:
        """
        ZOperation.__init__(self, ctx, op_name=f"{gt(Lng.OP_SELECT_PREDEFINED_TEAM)} {target_team_idx_list}")

        self.target_team_idx_list: list[int] = target_team_idx_list
        self.scroll_page_count: int = 0
        # ，。
        # ， 4 。
        self.max_scroll_page_count: int = max(
            [
                target_team_idx // self.TEAM_SCROLL_STEP
                for target_team_idx in target_team_idx_list
                if target_team_idx >= 0
            ],
            default=0,
        )

    @operation_node(Lng.OP_K_0508FF47CA, node_max_retry_times=10, is_start_node=True)
    def check_screen(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '实战模拟室', '预备编队')
        if result.is_success:
            return self.round_success(result.status)

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_0508FF47CA, status=Lng.UI_PREDEFINED_TEAM)
    @operation_node(Lng.OP_K_D144A4A65F)
    def click_team(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '实战模拟室', '预备编队',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_D144A4A65F)
    @node_from(from_name=Lng.OP_K_C4B0E20ABC)
    @operation_node(Lng.OP_K_7E58FB66D9)
    def choose_team(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('实战模拟室', '预备出战')
        result = self.round_by_ocr(self.last_screenshot, '预备出战', area=area,
                                   color_range=[[240, 240, 240], [255, 255, 255]])
        if result.is_success:
            return self.round_success(result.status)

        team_list = self.ctx.team_config.team_list

        for target_team_idx in self.target_team_idx_list:
            if team_list is None or target_team_idx >= len(team_list):
                return self.round_fail(f'选择的预备编队下标错误 {target_team_idx}')

            target_team_name = team_list[target_team_idx].name

            ocr_map = self.ctx.ocr.run_ocr(self.last_screenshot)
            target_list = list(ocr_map.keys())
            best_match = difflib.get_close_matches(target_team_name, target_list, n=1)

            if best_match is None or len(best_match) == 0:
                return self.round_fail(f'当前页未找到编队 {target_team_name}')

            ocr_result: MatchResultList = ocr_map.get(best_match[0], None)
            if ocr_result is None or ocr_result.max is None:
                return self.round_fail(f'当前页未找到编队 {target_team_name}')

            to_click = ocr_result.max.center + Point(200, 0)
            self.ctx.controller.click(to_click)

            time.sleep(0.5)

        return self.round_wait(wait=1)

    @node_from(from_name=Lng.OP_K_7E58FB66D9, success=False)
    @operation_node(Lng.OP_K_C4B0E20ABC)
    def try_find_team(self) -> OperationRoundResult:
        self.scroll_page_count += 1
        if self.scroll_page_count > self.max_scroll_page_count:
            return self.round_fail('选择配队失败')

        drag_start = Point(self.ctx.controller.standard_width // 2, self.ctx.controller.standard_height // 2)
        drag_end = drag_start + Point(0, -500)
        self.ctx.controller.drag_to(start=drag_start, end=drag_end)
        return self.round_success(wait=1)

    @node_from(from_name=Lng.OP_K_7E58FB66D9)
    @operation_node(Lng.OP_K_10E53103A4)
    def click_confirm(self) -> OperationRoundResult:
        result = self.round_by_find_and_click_area(self.last_screenshot, '实战模拟室', '预备出战')
        if result.is_success:
            time.sleep(0.5)
            self.ctx.controller.mouse_move(ScreenNormalWorldEnum.UID.value.center)  # See code.
            return self.round_success(result.status, wait=0.5)
        else:
            return self.round_retry(result.status, wait=1)


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.init_ocr()

    from one_dragon.utils import debug_utils
    screen = debug_utils.get_debug_image('img')
    print(ctx.ocr.run_ocr(screen))


if __name__ == '__main__':
    __debug()

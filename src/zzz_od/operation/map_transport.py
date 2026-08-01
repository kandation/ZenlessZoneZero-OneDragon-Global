from one_dragon.base.geometry.point import Point
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.i18n.ocr_text import ocr_text
from zzz_od.context.zzz_context import ZContext
from zzz_od.game_data.map_area import MapArea
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class MapTransport(ZOperation):
    """Execute teleport on the map interface (select area -> select teleport point -> click teleport)"""

    def __init__(self, ctx: ZContext, area_name: str, tp_name: str) -> None:
        ZOperation.__init__(self, ctx,
                            op_name=f"{gt(Lng.OP_K_C63DD3E808)} {gt(area_name, 'game')} {gt(tp_name, 'game')}")

        self.area_name: str = area_name
        self.tp_name: str = tp_name
        self._reselect_area_times: int = 0

    @node_from(from_name=Lng.OP_K_A39D077168, success=False)
    @operation_node(Lng.UI_K_97D03D4621, is_start_node=True)
    def choose_area(self) -> OperationRoundResult:
        self._reselect_area_times += 1
        if self._reselect_area_times > 3:
            return self.round_fail(self.previous_node.result.status)

        area_name_list: list[str] = []
        for area in self.ctx.map_service.area_list:
            area_name_list.append(ocr_text(area.area_name))

        target_area: MapArea = self.ctx.map_service.area_name_map[self.area_name]
        target_area_idx: int = str_utils.find_best_match_by_difflib(ocr_text(target_area.area_name), area_name_list)

        ocr_result_map = self.ctx.ocr.run_ocr(self.last_screenshot)
        max_current_area_idx: int = -1
        for ocr_result, mrl in ocr_result_map.items():
            current_idx = str_utils.find_best_match_by_difflib(ocr_result, area_name_list)
            if current_idx is None or current_idx < 0:
                continue
            if current_idx == target_area_idx:
                self.ctx.controller.click(mrl.max.center)
                return self.round_success(wait=1)
            elif current_idx > max_current_area_idx:
                max_current_area_idx = current_idx

        if max_current_area_idx < 0:
            return self.round_retry('未识别到地图区域', wait=0.5)

        start_point = Point(self.ctx.controller.standard_width // 2, self.ctx.controller.standard_height // 2)
        if max_current_area_idx > target_area_idx:
            end_point = start_point + Point(500, 0)
        else:
            end_point = start_point - Point(500, 0)
        self.ctx.controller.drag_to(start=start_point, end=end_point)
        return self.round_retry(wait=0.5)

    @node_from(from_name=Lng.UI_K_97D03D4621)
    @operation_node(Lng.OP_K_A39D077168, node_max_retry_times=10)
    def choose_tp(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('地图', '传送点名称')
        ocr_map = self.ctx.ocr.crop_and_run_ocr(self.last_screenshot, area.rect)
        if len(ocr_map) == 0:
            return self.round_retry('未识别到传送点', wait_round_time=1)

        target_point = None
        display_tp_list: list[str] = []
        for ocr_str, mrl in ocr_map.items():
            if mrl.max is None:
                continue
            ocr_tp_name = self.ctx.map_service.get_best_match_tp(self.area_name, ocr_str)
            if ocr_tp_name is None:
                continue
            display_tp_list.append(ocr_tp_name)
            if self.tp_name == ocr_tp_name:
                target_point = area.left_top + mrl.max.center

        if target_point is not None:
            self.ctx.controller.click(target_point)
            return self.round_success(wait=1)

        area_tp_list: list[str] = self.ctx.map_service.area_name_map[self.area_name].tp_list
        left_cnt: int = 0
        for area_tp in area_tp_list:
            if area_tp == self.tp_name:
                break
            if area_tp in display_tp_list:
                left_cnt += 1

        if left_cnt > 0:
            from_point = area.center + Point(-20, -20)
            end_point = from_point + Point(-800, 0)
            self.ctx.controller.drag_to(start=from_point, end=end_point)
        else:
            from_point = area.center + Point(-20, -20)
            end_point = from_point + Point(750, 0)
            self.ctx.controller.drag_to(start=from_point, end=end_point)
        return self.round_retry(wait=1, data=left_cnt)

    @node_from(from_name=Lng.OP_K_A39D077168)
    @operation_node(Lng.OP_K_26A5C575C2)
    def click_tp(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(
            self.last_screenshot, '地图', '确认', success_wait=1, retry_wait=1,
        )

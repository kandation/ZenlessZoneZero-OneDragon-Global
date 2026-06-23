import difflib

from one_dragon.base.geometry.point import Point
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import cv2_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from zzz_od.context.zzz_context import ZContext
from zzz_od.game_data.compendium import CompendiumMissionType
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class MissionTypeTargetWrapper:

    def __init__(self):
        pass


class CompendiumChooseMissionType(ZOperation):

    def __init__(self, ctx: ZContext, mission_type: CompendiumMissionType):
        """
        Tab  
           
        :param ctx:
        """
        ZOperation.__init__(
            self, ctx,
            op_name='{} {} {}'.format(
                gt(Lng.UI_K_F9AC8D4741, 'game'),
                gt(Lng.OP_K_7CBC7FC245, 'game'),
                gt(mission_type.mission_type_name, 'game')
            )
        )

        self.mission_type: CompendiumMissionType = mission_type

    @operation_node(Lng.OP_K_98C426B4C2, is_start_node=True, node_max_retry_times=20)
    def choose_mission_type(self) -> OperationRoundResult:
        if self.mission_type.is_agent_plan:
            return self.round_success(status=Lng.STATUS_K_B66F11B868)

        area = self.ctx.screen_loader.get_area('快捷手册', '副本列表')

        mission_type_list: list[CompendiumMissionType] = self.ctx.compendium_service.get_same_category_mission_type_list(self.mission_type.mission_type_name)
        if mission_type_list is None:
            return self.round_fail(f'非法的副本分类 {self.mission_type.mission_type_name}')

        before_target_cnt: int = 0  # See code.
        target_idx: int = -1
        target_list = []
        name_to_idx = {}  # ，
        for idx, mission_type in enumerate(mission_type_list):
            if mission_type.mission_type_name == self.mission_type.mission_type_name:
                target_idx = idx
            name = gt(mission_type.mission_type_name, 'game')
            target_list.append(name)
            name_to_idx[name] = idx
            # See code.
            for alias in mission_type.alias_list:
                alias_name = gt(alias, 'game')
                target_list.append(alias_name)
                name_to_idx[alias_name] = idx

        if target_idx == -1:
            return self.round_fail(f'非法的副本分类 {self.mission_type.mission_type_name}')

        target_point: Point | None = None
        ocr_results = self.ctx.ocr.crop_and_run_ocr(self.last_screenshot, area.rect)
        for ocr_result, mrl in ocr_results.items():
            if mrl.max is None:
                continue

            results = difflib.get_close_matches(ocr_result, target_list, n=1)

            if results is None or len(results) == 0:
                continue

            idx = name_to_idx.get(results[0], -1)
            if idx == target_idx:
                target_point = area.left_top + mrl.max
                break
            elif idx < target_idx:
                before_target_cnt += 1

        if target_point is None:
            return self.handle_scroll(area.rect)

        return self.handle_go_button(self.last_screenshot, target_point)

    @node_from(from_name=Lng.OP_K_98C426B4C2, status=Lng.STATUS_K_B66F11B868)
    @operation_node(Lng.OP_K_E2BAD34E32, node_max_retry_times=10)
    def choose_mission_type_by_agent(self) -> OperationRoundResult:
        """
        Method specifically for handling "Agent Plan Training".
        """
        tab_name = self.mission_type.category.tab.tab_name
        # --，
        if self.mission_type.category.category_name == '恶名狩猎':
            area = self.ctx.screen_loader.get_area("快捷手册", "目标列表-训练-恶名狩猎")
        else:
            area = self.ctx.screen_loader.get_area("快捷手册", f"目标列表-{tab_name}")
        part = cv2_utils.crop_image_only(self.last_screenshot, area.rect)

        click_pos = cv2_utils.find_character_avatar_center_with_offset(
            part,
            area_offset=(area.left_top.x, area.left_top.y),
            click_offset=(0, -80),  # 80，
            min_area=800
        )

        if click_pos is None:
            log.debug(*log_nt('No valid agent avatar found, performing swipe operation'))
            return self.handle_scroll(area.rect)

        target_point = Point(click_pos[0], click_pos[1])
        log.debug(*log_pt('Found agent target, final point: %(p0)s', target_point))
        return self.handle_go_button(self.last_screenshot, target_point)

    def handle_scroll(self, area: Rect) -> OperationRoundResult:
        """
        Handle scroll operation
        Currently only need to scroll down
        """
        # See code.
        start = area.center + Point(-100, 0)
        end = start + Point(0, 300 * -1)
        self.ctx.controller.drag_to(start=start, end=end)
        return self.round_retry(status=f'找不到 {self.mission_type.mission_type_name}', wait=1)

    def handle_go_button(self, screen, target_point: Point) -> OperationRoundResult:
        """
        Handle the go button click logic
        """
        area = self.ctx.screen_loader.get_area('快捷手册', '前往列表')
        go_rect = area.rect
        ocr_results = self.ctx.ocr.crop_and_run_ocr(screen, go_rect)

        target_go_point: Point | None = None
        for ocr_result, mrl in ocr_results.items():
            if mrl.max is None:
                continue
            if not str_utils.find_by_lcs(gt(Lng.UI_K_60233828B6, 'game'), ocr_result, percent=0.5):
                continue
            for mr in mrl:
                go_point = go_rect.left_top + mr.center
                if go_point.y <= target_point.y:
                    continue
                if target_go_point is None or go_point.y < target_go_point.y:
                    target_go_point = go_point

        if target_go_point is None:
            # See code.
            start = area.center
            end = start + Point(0, -200)
            self.ctx.controller.drag_to(start=start, end=end)
            return self.round_retry(status=Lng.STATUS_K_D9E9D5B13A, wait=1)

        self.ctx.controller.click(target_go_point)
        return self.round_success(wait=1)

    @node_from(from_name=Lng.OP_K_98C426B4C2)
    @node_from(from_name=Lng.OP_K_E2BAD34E32)
    @operation_node(Lng.OP_CONFIRM)
    def confirm(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '快捷手册', '传送确认',
                                                 success_wait=5, retry_wait=1)


def __debug():
    ctx = ZContext()
    ctx.init_by_config()
    ctx.init_ocr()
    ctx.run_context.start_running()
    target = ctx.compendium_service.get_mission_type_data('训练', '区域巡防', '高塔与巨炮')
    op = CompendiumChooseMissionType(ctx, target)
    op.execute()


if __name__ == '__main__':
    __debug()

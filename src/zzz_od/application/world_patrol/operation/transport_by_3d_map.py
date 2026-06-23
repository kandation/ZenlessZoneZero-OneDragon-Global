import random
import time

from one_dragon.base.geometry.point import Point
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.base.screen import screen_utils
from one_dragon.base.screen.screen_area import ScreenArea
from one_dragon.utils import cv2_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from zzz_od.application.world_patrol.world_patrol_area import (
    WorldPatrolArea,
    WorldPatrolLargeMapIcon,
)
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class TransportBy3dMap(ZOperation):

    def __init__(
            self,
            ctx: ZContext,
            area: WorldPatrolArea,
            tp_name: str,
    ):
        """
        Use 3D map to teleport to specified teleport point.
        """
        ZOperation.__init__(self, ctx, op_name=gt(Lng.OP_TELEPORT))

        self.target_area: WorldPatrolArea = area
        self.target_tp_name: str = tp_name

    @operation_node(Lng.OP_K_606FBC0F06, is_start_node=True)
    def back_at_first(self) -> OperationRoundResult:
        current_screen = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['3D地图'])
        if current_screen == '3D地图':
            return self.round_success(status=current_screen)
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_606FBC0F06)
    @operation_node(Lng.OP_K_D09CBBCE58)
    def open_map(self) -> OperationRoundResult:
        current_screen = screen_utils.get_match_screen_name(self.ctx, self.last_screenshot, screen_name_list=['3D地图'])
        if current_screen == '3D地图':
            self.ctx.screen_loader.update_current_screen_name(current_screen)
            return self.round_success()

        mini_map = self.ctx.world_patrol_service.cut_mini_map(self.last_screenshot)
        if mini_map.play_mask_found:
            # ；，3D
            self.round_by_click_area('大世界', '小地图')  # See code.

            return self.round_wait(status='点击打开3D地图', wait=1)
        else:
            return self.round_retry(status=Lng.STATUS_K_BAD8372016, wait=1)

    @node_from(from_name=Lng.OP_K_E2A58D1CBB, success=False)  # See code.
    @node_from(from_name=Lng.OP_K_47AD57D784)  # →  →
    @node_from(from_name=Lng.OP_K_606FBC0F06, status=Lng.STATUS_K_C0FE612984)
    @node_from(from_name=Lng.OP_K_D09CBBCE58)
    @operation_node(Lng.UI_K_97D03D4621, node_max_retry_times=20)
    def choose_area(self) -> OperationRoundResult:
        if self.target_area.parent_area is None:
            target_area_name = self.target_area.area_name
        else:
            target_area_name = self.target_area.parent_area.area_name

        area = self.ctx.screen_loader.get_area('3D地图', '区域-区域列表')
        ocr_result_map = self.ctx.ocr_service.get_ocr_result_map(self.last_screenshot, rect=area.rect)

        ocr_word_list = list(ocr_result_map.keys())
        target_cn = gt(target_area_name, 'game')

        # + （cutoff=0.8 ，""""）
        target_word_idx = str_utils.find_in_list_with_fuzzy(target_cn, ocr_word_list, cutoff=0.8)
        if target_word_idx is not None:
            mrl = ocr_result_map.get(ocr_word_list[target_word_idx])
            if mrl.max is not None:
                self.ctx.controller.click(mrl.max.center)
                return self.round_success(wait=1)

        # + （，，）
        order_cn_list = [i.area_name for i in self.ctx.world_patrol_service.area_list]
        is_target_after: bool = str_utils.is_target_after_ocr_list(
            target_cn=target_area_name,
            order_cn_list=order_cn_list,
            ocr_result_list=ocr_word_list,
            cutoff=0.8,
        )

        start_point = area.center
        end_point = start_point + Point(0, 400 * (-1 if is_target_after else 1))
        self.ctx.controller.drag_to(start=start_point, end=end_point)
        # OCR
        return self.round_retry(wait=1)

    @node_from(from_name=Lng.UI_K_97D03D4621)
    @operation_node(Lng.OP_K_192BB969CB)
    def expand_sub_area(self) -> OperationRoundResult:
        if self.target_area.parent_area is None:
            return self.round_success(status=Lng.STATUS_K_27B1504194)

        return self.round_by_click_area('3D地图', '按钮-当前子区域')

    @node_from(from_name=Lng.OP_K_192BB969CB)
    @operation_node(Lng.OP_K_E2A58D1CBB, node_max_retry_times=6)
    def choose_sub_area(self) -> OperationRoundResult:
        return self.round_by_ocr_and_click(
            self.last_screenshot, self.target_area.area_name,
            self.ctx.screen_loader.get_area('3D地图', '区域-子区域列表'),
            retry_wait=1,
        )

    @node_from(from_name=Lng.OP_K_192BB969CB, status=Lng.STATUS_K_27B1504194)
    @node_from(from_name=Lng.OP_K_E2A58D1CBB)
    @operation_node(Lng.OP_K_8294E0ED39)
    def open_filter(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '3D地图', '标题-标识点筛选')
        if result.is_success:
            return self.round_success(status=result.status)

        self.round_by_click_area('3D地图', '按钮-筛选')
        return self.round_retry(wait=1)

    @node_from(from_name=Lng.OP_K_8294E0ED39)
    @operation_node(Lng.OP_K_4ABBD93A32)
    def choose_filter(self) -> OperationRoundResult:
        if self.target_area.is_hollow:
            target_word = '裂隙信标'
        else:
            target_word = '传送'

        return self.round_by_ocr_and_click(
            self.last_screenshot, target_word,
            self.ctx.screen_loader.get_area('3D地图', '区域-筛选选项'),
            retry_wait=1,
        )

    @node_from(from_name=Lng.OP_K_4ABBD93A32)
    @operation_node(Lng.OP_K_61D93BC29B)
    def close_filter(self) -> OperationRoundResult:
        current_screen = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['3D地图'])
        if current_screen == '3D地图':
            return self.round_success(status=current_screen)

        self.round_by_click_area('3D地图', '按钮-关闭筛选')
        return self.round_wait(status='关闭筛选', wait=1)

    @node_from(from_name=Lng.OP_K_61D93BC29B)
    @operation_node(Lng.OP_K_58C812C241, is_start_node=False)
    def click_mini_scale(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('3D地图', '按钮-最小缩放')
        start_point = area.center
        end_point = start_point + Point(-300, 0)
        self.ctx.controller.drag_to(start=start_point, end=end_point)
        return self.round_success()

    @node_from(from_name=Lng.OP_K_58C812C241)
    @operation_node(Lng.OP_K_2E5E8BB0CB)
    def init_tp_search(self) -> OperationRoundResult:
        """
        Initialize teleport point search: get target teleport point info and search parameters.
        """
        # See code.
        large_map = self.ctx.world_patrol_service.get_large_map_by_area_full_id(self.target_area.full_id)
        icon_word_list = []
        target_icon: WorldPatrolLargeMapIcon = None
        for i in large_map.icon_list:
            icon_word_list.append(i.icon_name)
            if i.icon_name == self.target_tp_name:
                target_icon = i

        if target_icon is None:
            log.error(*log_pt('Target teleport point configuration not found %(p0)s', self.target_tp_name))
            return self.round_fail(f'未找到目标传送点配置 {self.target_tp_name}')

        # See code.
        self.large_map = large_map
        self.icon_word_list = icon_word_list
        self.target_icon = target_icon
        self.map_area = self.ctx.screen_loader.get_area('3D地图', '区域-地图')

        log.info(*log_pt('Initialization teleport search completed, target: %(p0)s', self.target_tp_name))
        return self.round_success()

    @node_from(from_name=Lng.OP_K_2E5E8BB0CB)
    @operation_node(Lng.OP_K_DB2CEE37EA, node_max_retry_times=8)
    def search_tp_icon_loop(self) -> OperationRoundResult:
        """
        Teleport point search main loop:
Atomic interaction and navigation strategy:
1. Recon - Find all visible teleport point icons in current screen.
2. Decision point - Choose action based on whether icons are present in screen.
3. Interaction and recognition - Click an icon and recognize its name.
4. Navigation calculation - Match check or calculate precise drag direction.
5. Execution and loop - Execute precise drag operation and restart process.
        """
        # 1:  -
        part = cv2_utils.crop_image_only(self.last_screenshot, self.map_area.rect)

        template1 = self.ctx.template_loader.get_template('map', '3d_map_tp_icon_1')
        all_mrl = cv2_utils.match_template(
            source=part,
            template=template1.raw,
            mask=template1.mask,
            threshold=0.5,
            only_best=False,
            ignore_inf=True,
        )

        # 2:  -
        if len(all_mrl) == 0:
            # A： -
            log.debug(*log_nt('No teleport icon in image, performing random drag'))
            self._perform_random_drag(self.map_area)
            return self.round_retry(wait=0.5)  # See code.

        # B： -
        log.debug(*log_pt('Found %(p0)s teleport icons in image, checking one by one', len(all_mrl)))

        # ，
        navigation_reference = None  # See code.
        for idx, selected_icon in enumerate(all_mrl):
            log.debug(*log_pt('Checking icon %(p0)s/%(p1)s', idx + 1, len(all_mrl)))

            # 3:  -
            # See code.
            click_pos = selected_icon.center + self.map_area.left_top
            self.ctx.controller.click(click_pos)
            time.sleep(1)
            self.screenshot()

            # See code.
            found_go = self.round_by_find_area(
                screen=self.last_screenshot,
                screen_name='3D地图',
                area_name='按钮-前往',
            )

            if found_go.is_fail:
                log.warning(*log_nt('Go button not found after clicking icon'))
                continue  # See code.

            # OCR
            transport_area = self.ctx.screen_loader.get_area('3D地图', '标题-当前选择传送点')
            ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
                self.last_screenshot,
                rect=transport_area.rect,
            )

            if len(ocr_result_list) == 0:
                log.warning(*log_nt('OCR failed to recognize teleport point name'))
                continue  # See code.

            recognized_name = ocr_result_list[0].data
            log.debug(*log_pt('OCR recognized teleport point name: %(p0)s', recognized_name))

            # See code.
            icon_idx = str_utils.find_best_match_by_difflib(gt(recognized_name, 'game'), self.icon_word_list)
            if icon_idx is None or icon_idx < 0:
                log.warning(*log_pt('Cannot match teleport point name: %(p0)s', recognized_name))
                continue  # See code.

            matched_icon = self.large_map.icon_list[icon_idx]
            log.debug(*log_pt('Successfully matched waypoint: %(p0)s', matched_icon.icon_name))
            current_icon_name = matched_icon.icon_name

            # 4:
            if current_icon_name == self.target_tp_name:
                # ！
                log.info(*log_pt('Found target teleport: %(p0)s', self.target_tp_name))
                return self.round_success()

            # See code.
            if navigation_reference is None:
                navigation_reference = matched_icon
                log.debug(*log_pt('Record navigation reference point: %(p0)s (%(p1)s, %(p2)s)', matched_icon.icon_name, matched_icon.lm_pos.x, matched_icon.lm_pos.y))

        # ，，
        if navigation_reference is not None:
            # 5:
            log.debug(*log_pt('Current reference position: %(p0)s(%(p1)s, %(p2)s)', navigation_reference.icon_name, navigation_reference.lm_pos.x, navigation_reference.lm_pos.y))
            log.debug(*log_pt('Target position: %(p0)s(%(p1)s, %(p2)s)', self.target_tp_name, self.target_icon.lm_pos.x, self.target_icon.lm_pos.y))

            # See code.
            dx = self.target_icon.lm_pos.x - navigation_reference.lm_pos.x
            dy = self.target_icon.lm_pos.y - navigation_reference.lm_pos.y

            # （）
            drag_distance = 300
            if abs(dx) > abs(dy):
                # X
                # (dx>0)，(drag_x<0)
                drag_x = -drag_distance if dx > 0 else drag_distance
                drag_y = -int(drag_distance * (dy / abs(dx))) if dx != 0 else 0
            else:
                # Y
                # (dy>0)，(drag_y<0)
                drag_y = -drag_distance if dy > 0 else drag_distance
                drag_x = -int(drag_distance * (dx / abs(dy))) if dy != 0 else 0

            start_point = self.map_area.center
            end_point = start_point + Point(drag_x, drag_y)

            log.debug(*log_pt('Exact drag: from %(p0)s(%(p1)s, %(p2)s) to %(p3)s(%(p4)s, %(p5)s) offset(%(p6)s, %(p7)s) -> direction(%(p8)s, %(p9)s)', navigation_reference.icon_name, navigation_reference.lm_pos.x, navigation_reference.lm_pos.y, self.target_icon.icon_name, self.target_icon.lm_pos.x, self.target_icon.lm_pos.y, dx, dy, drag_x, drag_y))

            self.ctx.controller.drag_to(start=start_point, end=end_point)
        else:
            # ，
            log.debug(*log_nt('All icon recognition failed, performing random drag'))
            self._perform_random_drag(self.map_area)

        # See code.
        return self.round_retry(wait=0.5)

    def _perform_random_drag(self, map_area: ScreenArea):
        """Perform random direction drag"""
        # See code.
        directions = [
            Point(300, 0),    # See code.
            Point(-300, 0),   # See code.
            Point(0, 300),    # See code.
            Point(0, -300),   # See code.
            Point(300, 300),  # See code.
            Point(-300, -300), # See code.
            Point(300, -300), # See code.
            Point(-300, 300), # See code.
        ]

        direction = random.choice(directions)
        start_point = map_area.center
        end_point = start_point + direction

        log.debug(*log_pt('Random drag: %(p0)s', direction))
        self.ctx.controller.drag_to(start=start_point, end=end_point)

    @node_from(from_name=Lng.OP_K_DB2CEE37EA, success=False)  # See code.
    @operation_node(Lng.OP_K_47AD57D784)
    def close_area_info_popup(self) -> OperationRoundResult:
        """Close the residual teleport point info popup after search failure"""
        self.round_by_find_and_click_area(self.last_screenshot, '3D地图', '按钮-区域信息-关闭')
        return self.round_success()

    @node_from(from_name=Lng.OP_K_DB2CEE37EA)
    @operation_node(Lng.OP_K_BE5C1BFB70)
    def click_go(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(
            self.last_screenshot,
            '3D地图', '按钮-前往',
            until_not_find_all=[('3D地图', '按钮-前往')],
            retry_wait=1,
        )

    @node_from(from_name=Lng.OP_K_BE5C1BFB70)
    @operation_node(Lng.OP_K_0907F145B7)
    def back_at_last(self) -> OperationRoundResult:
        # allow_battle=True: ，()
        op = BackToNormalWorld(self.ctx, allow_battle=True)
        op_result = op.execute()
        if op_result.success and op_result.status in {'发现地图', '大世界-战斗'}:
            # ，/；
            # ， screen ，。
            screen_name = '大世界-普通'
            if self.target_area.is_hollow:
                screen_name = '大世界-勘域'
            self.ctx.screen_loader.update_current_screen_name(screen_name)
        return self.round_by_op_result(op_result)


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.world_patrol_service.load_data()

    area = None
    for i in ctx.world_patrol_service.area_list:
        if i.full_id == 'former_employee_community':
            area = i
            break

    tp_name = '职工宿舍西区'

    op = TransportBy3dMap(ctx, area, tp_name)

    ctx.run_context.start_running()
    op.execute()
    ctx.run_context.stop_running()


if __name__ == '__main__':
    __debug()

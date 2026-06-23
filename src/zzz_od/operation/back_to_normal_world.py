from cv2.typing import MatLike

from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import cv2_utils, str_utils
from one_dragon.utils.i18_utils import gt
from zzz_od.context.zzz_context import ZContext
from zzz_od.game_data.agent import AgentEnum
from zzz_od.hollow_zero.event import hollow_event_utils
from zzz_od.hollow_zero.hollow_exit_by_menu import HollowExitByMenu
from zzz_od.operation.map_transport import MapTransport
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class BackToNormalWorld(ZOperation):

    def __init__(self, ctx: ZContext, ensure_normal_world: bool = False, allow_battle: bool = False):
        """
        Must ensure that no matter how it is called, it returns to the normal world so that subsequent operations can be executed.

        Args:
            ctx (ZContext): Context
            ensure_normal_world (bool): Whether to return to the normal world
            allow_battle (bool): Whether to allow direct return to success in battle state (used after teleportation in farming mode, let caller handle battle).
                If enabled, the caller must handle the returned status='Normal World - Battle', otherwise the character will be stuck in the battle screen.
        """
        ZOperation.__init__(self, ctx, op_name=gt(Lng.OP_RETURN_TO_WORLD))

        self.ensure_normal_world: bool = ensure_normal_world  # See code.
        self.allow_battle: bool = allow_battle  # See code.
        self.handle_init()

    def handle_init(self) -> None:
        self.last_dialog_idx: int = -1  # See code.
        self.click_exit_battle: bool = False  # See code.
        self.prefer_dialog_confirm: bool = False  # ，/

    @node_from(from_name=Lng.OP_K_B2A1945B69, success=False)
    @node_from(from_name=Lng.OP_K_96865157B1)
    @node_from(from_name=Lng.OP_K_96865157B1, success=False)
    @node_from(from_name=Lng.OP_K_064205E377, success=False)
    @operation_node(Lng.OP_K_0508FF47CA, is_start_node=True, node_max_retry_times=60)
    def check_screen_and_run(self) -> OperationRoundResult:
        """
        Identify the game screen
        :return:
        """
        screen_name_list = ['大世界-普通', '大世界-勘域']
        current_screen = self.check_and_update_current_screen()
        if current_screen in screen_name_list:
            if current_screen == '大世界-勘域':
                already_transport = self.previous_node.name == '执行传送' and self.previous_node.is_success
                if self.ensure_normal_world and not already_transport:
                    return self.round_success('传送到录像店')

            return self.round_success(status=current_screen)

        result = self.round_by_goto_screen(screen=self.last_screenshot, screen_name='大世界-普通', retry_wait=None)
        if result.is_success:
            return self.round_success(result.status)

        if (not result.is_fail  # fail
                and self.ctx.screen_loader.current_screen_name is not None):
            return self.round_wait(result.status, wait=1)

        mini_map = self.ctx.world_patrol_service.cut_mini_map(self.last_screenshot)
        if mini_map.play_mask_found:
            return self.round_success(status=Lng.STATUS_K_7BEF03E0F1)

        # See code.
        result = self.round_by_find_and_click_area(self.last_screenshot, '画面-通用', '左上角-街区')
        if result.is_success:
            return self.round_retry(result.status, wait=1)


        # -（，！）
        result = self.round_by_find_and_click_area(self.last_screenshot, '战斗-菜单', '按钮-退出战斗')
        if result.is_success:
            self.click_exit_battle = True
            return self.round_retry(result.status, wait=1)
        if self.click_exit_battle:  # ，""
            result = self.round_by_find_and_click_area(self.last_screenshot, '战斗-菜单', '按钮-退出战斗-确认')
            if result.is_success:
                return self.round_retry(result.status, wait=1)
        self.click_exit_battle = False

        # -（-）
        result = self.round_by_find_and_click_area(self.last_screenshot, '战斗-菜单', '按钮-脱离卡死')
        if result.is_success:
            return self.round_success('脱离卡死', wait=1)

        # （）
        # ""，''""
        result = self.round_by_find_and_click_area(self.last_screenshot, '画面-通用', '返回')
        if result.is_success:
            return self.round_retry(result.status, wait=1)

        # See code.
        result = self.round_by_find_and_click_area(self.last_screenshot, '画面-通用', '关闭')
        if result.is_success:
            return self.round_retry(result.status, wait=1)

        # See code.
        # """"
        # ''，“” issue #2005
        result = self.round_by_find_and_click_area(self.last_screenshot, '画面-通用', '完成')
        if result.is_success:
            return self.round_retry(result.status, wait=1)

        # See code.
        result = hollow_event_utils.check_in_hollow(self.ctx, self.last_screenshot)
        if result is not None:
            op = HollowExitByMenu(self.ctx)
            op.execute()
            return self.round_retry(result, wait=1)

        # ：/，
        first_area = '对话框确认' if self.prefer_dialog_confirm else '对话框取消'
        second_area = '对话框取消' if self.prefer_dialog_confirm else '对话框确认'
        result = self.round_by_find_and_click_area(self.last_screenshot, '大世界', first_area)
        if result.is_success:
            self.prefer_dialog_confirm = not self.prefer_dialog_confirm
            return self.round_retry(result.status, wait=1)
        result = self.round_by_find_and_click_area(self.last_screenshot, '大世界', second_area)
        if result.is_success:
            self.prefer_dialog_confirm = not self.prefer_dialog_confirm
            return self.round_retry(result.status, wait=1)

        # See code.
        result = self.check_compendium(self.last_screenshot)
        if result is not None:
            return self.round_retry(result.status, wait=1)

        # See code.
        if self._check_agent_dialog(self.last_screenshot):
            return self._handle_agent_dialog(self.last_screenshot)

        # See code.
        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-普通攻击')
        if result.is_success:
            if self.allow_battle:
                # ，
                return self.round_success(status=Lng.STATUS_K_07371167E5)
            self.round_by_click_area('战斗画面', '菜单')
            return self.round_retry(result.status, wait=0.5)

        # （）
        # ，，，
        click_back = self.round_by_click_area('画面-通用', '返回')
        if click_back.is_success:
            # See code.
            # See code.
            # wait_round_time=1
            # See code.
            # issue #1357
            return self.round_retry(click_back.status, wait=0.5)
        else:
            return self.round_fail()

    @node_from(from_name=Lng.OP_K_0508FF47CA, status=Lng.STATUS_K_E67BC21C62)
    @operation_node(Lng.OP_K_064205E377)
    def confirm_escape_stuck(self) -> OperationRoundResult:
        """Confirm escape from stuck"""
        return self.round_by_find_and_click_area(self.last_screenshot, '战斗-菜单', '按钮-脱离卡死-确认', retry_wait=0.5)

    @node_from(from_name=Lng.OP_K_0508FF47CA, status=Lng.STATUS_K_F78B71D648)
    @node_from(from_name=Lng.OP_K_064205E377)
    @operation_node(Lng.OP_K_B2A1945B69, node_max_retry_times=60)
    def open_map(self) -> OperationRoundResult:
        """After escaping the stuck state, once the normal world is detected, immediately click the map button"""
        return self.round_by_find_and_click_area(self.last_screenshot, '大世界', '地图', retry_wait=0.5)

    @node_from(from_name=Lng.OP_K_B2A1945B69)
    @operation_node(Lng.OP_K_96865157B1)
    def do_transport(self) -> OperationRoundResult:
        """After opening the map, teleport to the video store room"""
        op = MapTransport(self.ctx, '录像店', '房间')
        return self.round_by_op_result(op.execute())

    def _check_agent_dialog(self, screen: MatLike) -> bool:
        """
        Check if there is an agent affinity dialog
        """
        area = self.ctx.screen_loader.get_area('大世界', '好感度标题')
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            image=screen,
            rect=area.rect,
        )
        ocr_word_list: list[str] = [i.data for i in ocr_result_list]
        agent_name_list = [i.value.agent_name for i in AgentEnum] + ['小黑']
        agent_name_list = [gt(i, 'game') for i in agent_name_list]
        idx1, idx2 = str_utils.find_most_similar(ocr_word_list, agent_name_list)
        return idx1 is not None and idx2 is not None

    def _handle_agent_dialog(self, screen: MatLike) -> OperationRoundResult | None:
        """
        Handle agent affinity dialog
        """
        area = self.ctx.screen_loader.get_area('大世界', '好感度选项')
        ocr_result_map = self.ctx.ocr.crop_and_run_ocr(screen, area.rect)
        if len(ocr_result_map) > 0:
            self.last_dialog_idx = 1  # See code.
            if self.last_dialog_idx >= len(ocr_result_map):  # 0
                self.last_dialog_idx = 0

            current_idx = -1
            for ocr_result, mrl in ocr_result_map.items():
                current_idx += 1
                if current_idx == self.last_dialog_idx:
                    self.ctx.controller.click(mrl.max.center + area.left_top)
                    return self.round_wait(ocr_result, wait=1)
        else:
            self.round_by_click_area('菜单', '返回')
            return self.round_wait('对话无选项', wait=1)

        return None

    def check_compendium(self, screen: MatLike) -> OperationRoundResult | None:
        """
        Check if in quick compendium
        """
        area = self.ctx.screen_loader.get_area('快捷手册', 'TAB列表')

        tab_list = self.ctx.compendium_service.data.tab_list
        target_word_list = [gt(i.tab_name, 'game') for i in tab_list]
        tab_num: int = 0

        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            image=screen,
            rect=area.rect,
        )
        for mr in ocr_result_list:
            idx = str_utils.find_best_match_by_difflib(mr.data, target_word_list)
            if idx is not None and idx >= 0:
                tab_num += 1

        if tab_num >= 2:  # tab
            return self.round_by_click_area('快捷手册', '按钮-退出')

        return None


def _debug() -> None:
    ctx = ZContext()
    ctx.init()
    ctx.run_context.start_running()
    op = BackToNormalWorld(ctx)
    op.execute()


if __name__ == '__main__':
    _debug()

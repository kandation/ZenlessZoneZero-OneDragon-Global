import time

import cv2

from one_dragon.base.geometry.point import Point
from one_dragon.base.matcher.match_result import MatchResult, MatchResultList
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation import Operation
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import NotifyTiming, node_notify
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.base.screen import screen_utils
from one_dragon.utils import cv2_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from typing import ClassVar
from zzz_od.application.hollow_zero.lost_void import lost_void_const
from zzz_od.application.hollow_zero.lost_void.lost_void_challenge_config import (
    LostVoidRegionType,
)
from zzz_od.application.hollow_zero.lost_void.lost_void_config import LostVoidConfig
from zzz_od.application.hollow_zero.lost_void.lost_void_run_record import (
    LostVoidRunRecord,
)
from zzz_od.application.hollow_zero.lost_void.operation.lost_void_run_level import (
    LostVoidRunLevel,
)
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.game_data.agent import Agent
from zzz_od.operation.agent_template_matcher import match_team_agent_template
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.choose_predefined_team import ChoosePredefinedTeam
from zzz_od.operation.compendium.tp_by_compendium import TransportByCompendium
from zzz_od.operation.deploy import Deploy
from one_dragon.i18n import Lng


class LostVoidApp(ZApplication):
    STATUS_ENOUGH_TIMES: ClassVar[str] = '完成通关次数'
    STATUS_AGAIN: ClassVar[str] = '继续挑战'
    STATUS_AGAIN_MATRIX: ClassVar[str] = '继续挑战-矩阵行动'

    def __init__(self, ctx: ZContext,
                 lost_void_debug: bool = False,
                 next_region_type: LostVoidRegionType = LostVoidRegionType.ENTRY):
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=lost_void_const.APP_ID,
            op_name=lost_void_const.APP_NAME,
        )
        self.config: LostVoidConfig = self.ctx.run_context.get_config(
            app_id=lost_void_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        self.run_record: LostVoidRunRecord = self.ctx.run_context.get_run_record(
            instance_idx=self.ctx.current_instance_idx,
            app_id=lost_void_const.APP_ID,
        )

        self.next_region_type = next_region_type  # See code.
        self.priority_agent_list: list[Agent] = []  # See code.

        self.use_priority_agent: bool = False  # UP
        self._entry_nav_click_cooldown_sec: float = 1.0
        self._entry_nav_last_click_at: float = 0.0

        # debug
        self.lost_void_debug = lost_void_debug

    @operation_node(Lng.OP_K_4812C920C7, is_start_node=True)
    def init_for_lost_void(self) -> OperationRoundResult:
        self._reset_entry_nav_click_cooldown()
        # See code.
        if self.run_record.is_finished_by_day:
            return self.round_success(LostVoidApp.STATUS_ENOUGH_TIMES)

        try:
            # See code.
            self.ctx.lost_void.init_before_run()
        except Exception:
            return self.round_fail('初始化失败')
        return self.round_success(LostVoidApp.STATUS_AGAIN)

    @node_from(from_name=Lng.OP_K_4812C920C7, status=STATUS_AGAIN)
    @operation_node(Lng.OP_K_9AC16F1573)
    def check_initial_screen(self) -> OperationRoundResult:
        if self.lost_void_debug:
            return self.round_success('迷失之地-大世界')
        result = self.round_by_find_and_click_area(self.last_screenshot, '迷失之地-大世界', '按钮-挑战-确认')
        # ：，
        if result.is_success:
            self.next_region_type = LostVoidRegionType.CHANLLENGE_TIME_TRAIL
            return self.round_wait(result.status, wait=1)

        mission_name = self.config.mission_name
        screen_name, can_go = self.check_screen_with_can_go(self.last_screenshot, f'迷失之地-{mission_name}')
        if screen_name == '迷失之地-大世界':
            return self.round_success('迷失之地-大世界')

        if can_go or screen_name == f'迷失之地-{mission_name}':
            return self.round_success('可前往副本画面')

        # ：，
        if screen_name == '迷失之地-入口':
            return self.round_success('迷失之地-入口')

        # ；
        can_go = self.check_current_can_go('快捷手册-作战')
        if can_go:
            return self.round_success('可前往快捷手册')

        return self.round_success('未识别初始画面', wait=1)

    @node_from(from_name=Lng.OP_K_9AC16F1573, status=Lng.STATUS_K_EF7C18CE86)
    @node_from(from_name=Lng.OP_K_9AC16F1573, status=Operation.STATUS_SCREEN_UNKNOWN)
    @node_from(from_name=Lng.OP_K_9AC16F1573, status=Lng.STATUS_K_AE73C7D6FB)
    @operation_node(Lng.OP_K_4C0CC8DE69)
    def tp_to_lost_void(self) -> OperationRoundResult:
        op = TransportByCompendium(self.ctx,
                                   '作战',
                                   '零号空洞',
                                   '迷失之地')
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_9AC16F1573, status=Lng.STATUS_K_84071C2F3F)
    @node_from(from_name=Lng.OP_K_9AC16F1573, status=Lng.STATUS_K_393D213EC1)
    @node_from(from_name=Lng.OP_K_4C0CC8DE69)
    @operation_node(Lng.OP_K_8D062277EF)
    def wait_lost_void_entry(self) -> OperationRoundResult:
        """Wait for the Lost Void entry to load."""
        return self._wait_for_lost_void_entry()

    def _wait_for_lost_void_entry(self) -> OperationRoundResult:
        """Wait for the Lost Void entry to finish loading."""
        result = self.round_by_find_and_click_area(self.last_screenshot, '迷失之地-入口', '按钮-更新弹窗-关闭')
        if result.is_success:
            return self.round_retry(result.status, wait=0.5)

        # UI：/“”“”
        # “”，
        if self.config.mission_name in ['战线肃清', '特遣调查']:
            result = self.round_by_find_area(self.last_screenshot, '迷失之地-入口', '按钮-常规')
            if result.is_success:
                return self.round_success(status=Lng.STATUS_K_393D213EC1)

        screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['迷失之地-入口'])
        if screen_name != '迷失之地-入口':
            return self.round_wait(status='等待画面加载', wait=1)
        return self.round_success(status=screen_name)

    @node_from(from_name=Lng.OP_K_8D062277EF)
    @node_from(from_name=Lng.OP_K_64FC211D03)
    @node_notify(when=NotifyTiming.CURRENT_DONE, send_image=False, detail=True)
    @operation_node(Lng.OP_K_D0FCF332A0)
    def check_bounty_commission_before(self) -> OperationRoundResult:
        """
        OCR '8000' :
        - 1: xxxx/8000 ()
        - 2: 8000/8000 ()

        :return:
        """
        if not self.config.is_bounty_commission_mode:
            if self.run_record.is_finished_by_day:
                return self.round_success(LostVoidApp.STATUS_ENOUGH_TIMES)
            if self.config.mission_name == '矩阵行动':
                return self.round_success(LostVoidApp.STATUS_AGAIN_MATRIX)
            return self.round_success(LostVoidApp.STATUS_AGAIN)

        TARGET_SCORE = '8000'  # See code.

        # See code.
        area = self.ctx.screen_loader.get_area('迷失之地-入口', '区域-悬赏委托-进度')
        part = cv2_utils.crop_image_only(self.last_screenshot, area.rect)

        # OCR
        ocr_result_list = self.ctx.ocr.ocr(part)

        # '8000'
        target_count = sum(ocr_text.data.count(TARGET_SCORE) for ocr_text in ocr_result_list)

        # See code.
        if target_count == 1:
            # 8000, xxxx/8000 ()
            if self.config.mission_name == '矩阵行动':
                return self.round_success(LostVoidApp.STATUS_AGAIN_MATRIX)
            return self.round_success(LostVoidApp.STATUS_AGAIN)
        elif target_count == 2:
            # 8000, 8000/8000 ()
            if not self.run_record.bounty_commission_complete:
                self.run_record.bounty_commission_complete = True
            return self.round_success(LostVoidApp.STATUS_ENOUGH_TIMES)
        else:
            # (03),
            return self.round_retry(wait=0.5)

    # ==========  ==========

    @node_from(from_name=Lng.OP_K_D0FCF332A0, status=STATUS_AGAIN_MATRIX)
    @operation_node(Lng.OP_K_1905CE45F3)
    def matrix_goto_entry(self) -> OperationRoundResult:
        return self.round_by_goto_screen(screen_name='迷失之地-入口')

    @node_from(from_name=Lng.OP_K_1905CE45F3)
    @operation_node(Lng.OP_K_91CA897365, node_max_retry_times=300)
    def click_period_in_entry(self) -> OperationRoundResult:
        """Click the cycle tab on the entry page."""
        result = self.round_by_find_area(
            self.last_screenshot,
            '迷失之地-入口',
            '按钮-前往挑战',
        )
        if result.is_success:
            self._reset_entry_nav_click_cooldown()
            return self.round_success('已开放前往挑战')

        if self._is_entry_nav_click_on_cooldown():
            return self.round_retry('点击周期冷却', wait=0.1)

        result = self.round_by_find_and_click_area(
            self.last_screenshot,
            '迷失之地-入口',
            '按钮-周期',
            retry_wait=0.1,
        )
        if result.is_success:
            self._record_entry_nav_click()
            return self.round_wait('点击周期', wait=0.3)
        return self.round_retry('点击周期失败', wait=0.1)

    @node_from(from_name=Lng.OP_K_91CA897365, status=Lng.STATUS_K_36FFEB68A0)
    @operation_node(Lng.OP_K_B2D09EE451)
    def matrix_goto_challenge(self) -> OperationRoundResult:
        """Click 'Go to Challenge' at the Matrix operation entrance."""
        return self.round_by_find_and_click_area(
            self.last_screenshot,
            '迷失之地-入口',
            '按钮-前往挑战',
            success_wait=1,
            retry_wait=1,
        )

    @node_from(from_name=Lng.OP_K_B2D09EE451)
    @operation_node(Lng.OP_K_DCDC1B0407)
    def matrix_click_next_step(self) -> OperationRoundResult:
        """Click 'Next step' at the Matrix operation entrance."""
        return self.round_by_find_and_click_area(
            self.last_screenshot,
            '迷失之地-入口',
            '按钮-下一步',
            success_wait=1,
            retry_wait=1,
        )

    @node_from(from_name=Lng.OP_K_DCDC1B0407)
    @operation_node(Lng.OP_K_87412C9A85)
    def matrix_click_preset_team(self) -> OperationRoundResult:
        if self.ctx.lost_void.challenge_config.manually_choose_agent:
            return self.round_success('手动选取角色')
        area = self.ctx.screen_loader.get_area('迷失之地-矩阵行动', '预备编队')
        if area is not None:
            part = cv2_utils.crop_image_only(self.last_screenshot, area.rect)
            if cv2_utils.is_colorful(part):
                # ，
                return self.round_success(status=Lng.STATUS_K_419AB2C6DF, wait=1)

        # ，
        result = self.round_by_find_and_click_area(
            self.last_screenshot,
            '迷失之地-矩阵行动',
            '预备编队',
            success_wait=1,
        )
        if result.is_success:
            return self.round_wait(status='预备编队加载中', wait=0.5)

        return self.round_retry(status=Lng.STATUS_K_FEC2698E69, wait=0.5)

    @node_from(from_name=Lng.OP_K_87412C9A85)
    @operation_node(Lng.OP_K_635F255C02, node_max_retry_times=7)
    def matrix_select_team(self) -> OperationRoundResult:
        # ，50.5
        lcs_percent = 0.7 if self.node_retry_times < 5 else 0.5

        area = self.ctx.screen_loader.get_area('迷失之地-矩阵行动', '编队列表')
        main_team_area = self.ctx.screen_loader.get_area('迷失之地-矩阵行动', '主战编队槽')

        # See code.
        predefined_idx = self.ctx.lost_void.challenge_config.predefined_team_idx
        if predefined_idx == -1:
            predefined_idx = 0
        self.ctx.lost_void.predefined_team_idx = predefined_idx
        team_name = self.ctx.team_config.team_list[predefined_idx].name

        # See code.
        team_match_result = self.round_by_ocr_and_click(
            screen=self.last_screenshot,
            target_cn=team_name,
            lcs_percent=lcs_percent,
            remove_whitespace=True, # See code.
        )

        if team_match_result.is_success:
            # See code.
            time.sleep(0.5)
            self.screenshot()
            # ""
            ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
                image=self.last_screenshot,
                rect=main_team_area.rect,
            )
            success_msg = '已选择配队'
            if self.node_retry_times >= 5:
                success_msg += '(随机)'
            for ocr_text in ocr_result_list:
                if '主战' in ocr_text.data:
                    return self.round_success(success_msg, wait=1)
            return self.round_retry('未找到主战', wait=0.5)

        self.scroll_area(screen_name='迷失之地-矩阵行动', area_name='编队列表', direction='down')
        return self.round_retry(f'未找到{team_name}, 尝试向下滚动', wait=0.3)

    @node_from(from_name=Lng.OP_K_87412C9A85, status=Lng.STATUS_K_6CF0B6C2E1)
    @operation_node(Lng.OP_K_619EDAD384)
    def matrix_select_agent(self) -> OperationRoundResult:
        # See code.
        agent_list_str = self.ctx.lost_void.challenge_config.team_info
        # agent_list_str = ['anby', 'yeshunguang', 'ellen']
        # See code.
        agent_page_match_list: list[[int, Point] | None] = [None] * len(agent_list_str)

        agent_area = self.ctx.screen_loader.get_area('迷失之地-矩阵行动', '代理人列表')
        main_team_area = self.ctx.screen_loader.get_area('迷失之地-矩阵行动', '主战编队槽')

        # 1.
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            image=self.last_screenshot,
            rect=main_team_area.rect)
        if len(ocr_result_list) > 0:
            # See code.
            self.ctx.controller.click(ocr_result_list[0].center)
            time.sleep(0.5)
        for ocr_text in ocr_result_list:
            if '主战' in ocr_text.data:
                self.ctx.controller.click(ocr_text.center)
                time.sleep(0.5)

        # 2.
        found = 0
        max_swipe_times = 5
        for page in range(max_swipe_times):
            # See code.
            agent_mr_list = match_team_agent_template(self.ctx, self.last_screenshot, agent_area.rect, agent_list_str)
            # See code.
            for agent_idx in range(len(agent_list_str)):
                if agent_page_match_list[agent_idx] is not None:
                    continue
                for match_idx in range(len(agent_mr_list)):
                    if agent_list_str[agent_idx] == agent_mr_list[match_idx].data.agent_id:
                        agent_page_match_list[agent_idx] = [page, agent_mr_list[match_idx].center]
                        found += 1
                        break
            if found == len(agent_list_str):
                # ,
                break
            # See code.
            self.swipe_multiple_times(agent_area, 1, 1, 'down')
            self.screenshot()

        # See code.
        if found < len(agent_list_str):
            self.swipe_multiple_times(agent_area, max_swipe_times, 0.2, 'up')
            return self.round_retry('未找齐代理人')

        # 3.
        # noinspection PyUnboundLocalVariable
        self.swipe_multiple_times(agent_area, 1 + page, 0.2, 'up')
        for agent_loc in range(len(agent_page_match_list)):
            self.swipe_multiple_times(agent_area, agent_page_match_list[agent_loc][0], 0.2, 'down')
            self.ctx.controller.click(agent_page_match_list[agent_loc][1])
            time.sleep(0.5)
            self.swipe_multiple_times(agent_area, 1 + agent_page_match_list[agent_loc][0], 0.2, 'up')

        return self.round_success()

    # x
    def swipe_multiple_times(self, area, swipe_num, wait, direction) -> None:
        for _ in range(swipe_num):
            screen_utils.scroll_area(self.ctx, area, direction, 0.75, 0.25)
            time.sleep(wait)

    @node_from(from_name=Lng.OP_K_635F255C02)
    @node_from(from_name=Lng.OP_K_619EDAD384)
    @operation_node(Lng.OP_K_2ADE593E74)
    def matrix_click_support_agent(self) -> OperationRoundResult:
        """Click the support agent on the Matrix operation page."""
        return self.round_by_find_and_click_area(
            self.last_screenshot,
            '迷失之地-矩阵行动',
            '协战代理人',
            success_wait=1,
            retry_wait=1,
        )

    @node_from(from_name=Lng.OP_K_2ADE593E74)
    @operation_node(Lng.OP_K_F455AAB199, node_max_retry_times=300)
    def matrix_wait_support_panel(self) -> OperationRoundResult:
        ocr_result_map = self.ctx.ocr.run_ocr(self.last_screenshot)
        if self._find_ocr_text_mr(ocr_result_map, '代理人') is not None:
            return self.round_success('已出现代理人列表')
        return self.round_retry('等待代理人列表', wait=0.1)

    @node_from(from_name=Lng.OP_K_F455AAB199)
    @operation_node(Lng.OP_K_FB59546918)
    def matrix_select_support_agent(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('迷失之地-矩阵行动', '代理人列表')
        support_team_area = self.ctx.screen_loader.get_area('迷失之地-矩阵行动', '协战编队槽')
        support_team_property = self.ctx.screen_loader.get_area('迷失之地-矩阵行动', '协战代理人属性')
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            image=self.last_screenshot,
            rect=area.rect,
        )

        # UP, 60 (up, up60)
        center: Point | None = None
        for ocr_text in ocr_result_list:
            if ocr_text.data.lower() == 'up':
                # up
                center = ocr_text.center
                break
            elif center is None and ocr_text.data.lower() == '60':
                # 60
                center = ocr_text.center

        if center is None:
            return self.round_retry('未找到协战代理人', wait=0.5)
        self.ctx.controller.click(center)

        # ，OCR
        time.sleep(0.5)
        self.screenshot()
        # ""
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            image=self.last_screenshot,
            rect=support_team_area.rect,
        )

        for ocr_text in ocr_result_list:
            if '协战' in ocr_text.data:
                self.ctx.lost_void.challenge_config.clear_artifact_priority_in_battle()
                # ,
                ocr_result_list_1 = self.ctx.ocr_service.get_ocr_result_list(
                    image=self.last_screenshot,
                    rect=support_team_property.rect,
                )
                for ocr_text_1 in ocr_result_list_1:
                    text = ocr_text_1.data.replace('【', '[')
                    if text[0] == '[':
                        text = text[1:3]
                    self.ctx.lost_void.challenge_config.artifact_priority_in_battle.append(text)
                    log.info(*log_nt('Added co-op agent gear attribute to top priority: [%(p0)s]', p0=text))
                return self.round_success('已选择协战代理人')

        return self.round_retry('未找到协战', wait=0.5)

    @node_from(from_name=Lng.OP_K_FB59546918)
    @operation_node(Lng.OP_K_4925B7882B)
    def matrix_start_challenge(self) -> OperationRoundResult:
        """Click 'Start Challenge' on the Matrix operation page."""
        return self.round_by_find_and_click_area(
            self.last_screenshot,
            '迷失之地-矩阵行动',
            '按钮-开始挑战',
            success_wait=1,
            retry_wait=1,
        )

    # ==========  ==========

    @node_from(from_name=Lng.OP_K_D0FCF332A0, status=STATUS_AGAIN)
    @operation_node(Lng.OP_K_EBB18E6A28, node_max_retry_times=60)
    def goto_mission_screen(self) -> OperationRoundResult:
        mission_name = self.config.mission_name
        if mission_name in ['战线肃清', '特遣调查']:
            return self.round_success('需OCR入口导航')
        return self.round_by_goto_screen(screen_name=f'迷失之地-{mission_name}')

    @node_from(from_name=Lng.OP_K_EBB18E6A28, status=Lng.STATUS_K_7BF5BC06A0)
    @operation_node(Lng.OP_K_D861606810, node_max_retry_times=300)
    def click_regular_in_matrix_explore(self) -> OperationRoundResult:
        """Click the regular tab on the entry page."""
        mission_name = self.config.mission_name
        mission_area_name = f'按钮-{mission_name}'

        # ：（/）
        result = self.round_by_find_area(
            self.last_screenshot,
            '迷失之地-入口',
            mission_area_name,
        )
        if result.is_success:
            self._reset_entry_nav_click_cooldown()
            return self.round_success('已显示目标副本入口')

        if self._is_entry_nav_click_on_cooldown():
            return self.round_retry('点击常规冷却', wait=0.1)

        result = self.round_by_find_and_click_area(
            self.last_screenshot,
            '迷失之地-入口',
            '按钮-常规',
            retry_wait=0.1,
        )
        if result.is_success:
            self._record_entry_nav_click()
            return self.round_wait('点击常规', wait=0.3)
        return self.round_retry('点击常规失败', wait=0.1)

    @node_from(from_name=Lng.OP_K_D861606810, status=Lng.STATUS_K_3E078C8752)
    @operation_node(Lng.OP_K_C58F1AA902, node_max_retry_times=300)
    def click_target_mission_in_matrix_explore(self) -> OperationRoundResult:
        """Click the target mission entrance on the entry page."""
        mission_name = self.config.mission_name
        target_screen_name = f'迷失之地-{mission_name}'
        mission_area_name = f'按钮-{mission_name}'

        screen_name = self.check_and_update_current_screen(
            self.last_screenshot,
            screen_name_list=[target_screen_name],
        )
        if screen_name == target_screen_name:
            self._reset_entry_nav_click_cooldown()
            return self.round_success('已进入目标副本')

        if self._is_entry_nav_click_on_cooldown():
            return self.round_retry('点击目标副本冷却', wait=0.1)

        result = self.round_by_find_and_click_area(
            self.last_screenshot,
            '迷失之地-入口',
            mission_area_name,
            retry_wait=0.1,
        )
        if result.is_success:
            self._record_entry_nav_click()
            return self.round_wait('点击目标副本', wait=0.5)
        return self.round_retry('点击目标副本失败', wait=0.1)

    @node_from(from_name=Lng.OP_K_EBB18E6A28)
    @node_from(from_name=Lng.OP_K_C58F1AA902, status=Lng.STATUS_K_9790214422)
    @operation_node(Lng.OP_K_3067F8036B)
    def check_for_mission(self) -> OperationRoundResult:
        """
        Perform corresponding recognition for different mission types.
        :return:
        """
        mission_name = self.config.mission_name

        # UP
        if mission_name == '特遣调查':
            area = self.ctx.screen_loader.get_area('迷失之地-特遣调查', '区域-代理人头像')
            match_agent_list: list[MatchResult] = match_team_agent_template(self.ctx, self.last_screenshot, area.rect, None)

            # See code.
            match_agent_list.sort(key=lambda x: x.left_top.x)
            self.priority_agent_list = [x.data for x in match_agent_list]

            display_name: str = ', '.join([i.agent_name for i in self.priority_agent_list])
            log.info(*log_pt('Current agent list: [%(p0)s]', display_name))

            if len(self.priority_agent_list) > 0:
                return self.round_success()
            else:
                return self.round_retry(status=Lng.STATUS_K_504AF71F06, wait=1)
        else:
            return self.round_success()

    @node_from(from_name=Lng.OP_K_3067F8036B)
    @operation_node(Lng.OP_K_F01D639843)
    def open_strategy_list(self) -> OperationRoundResult:
        return self.round_by_click_area('迷失之地-战线肃清', '按钮-调查战略',
                                        success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_F01D639843)
    @operation_node(Lng.OP_K_4269B9A1C3)
    def choose_strategy(self) -> OperationRoundResult:
        current_screen_name = self.check_and_update_current_screen(
            self.last_screenshot, screen_name_list=['迷失之地-战线肃清', '迷失之地-特遣调查']
        )
        if current_screen_name is not None:
            return self.round_success(current_screen_name)

        # [DEBUG]
        config = self.ctx.lost_void.challenge_config
        log.debug(*log_pt('[Decision Check] Chase mode: %(p0)s, current challenge config: %(p1)s, preset survey strategy: %(p2)s', config.chase_new_mode, config.module_name, config.investigation_strategy))

        # See code.
        if config.chase_new_mode:
            return self._choose_strategy_by_chase_new_mode()
        # See code.
        else:
            return self._choose_strategy_by_ocr()

    def _choose_strategy_by_chase_new_mode(self) -> OperationRoundResult:
        """
        Selection logic in chase new mode
        """
        # See code.
        log.debug(*log_nt('[Chase Mode] Starting level-less circle pipeline analysis...'))
        no_level_context = self.ctx.cv_service.run_pipeline('调查战略无等级圈圈', self.last_screenshot)
        if no_level_context.is_success and no_level_context.contours:
            target_contour = no_level_context.contours[0]
            M = cv2.moments(target_contour)
            if M["m00"] == 0:
                log.debug(*log_nt('[Chase Mode] Contour area is zero, skip level-less strategy detection'))
            else:
                center_x = int(M["m10"] / M["m00"])
                center_y = int(M["m01"] / M["m00"])
                offset_x, offset_y = no_level_context.crop_offset
                click_pos = Point(center_x + offset_x, center_y + offset_y)
                log.debug(*log_pt('[Chase Mode] Found level-less strategy, click coord: %(p0)s (relative: (%(p1)s, %(p2)s), offset: %(p3)s)', click_pos, center_x, center_y, no_level_context.crop_offset))
                self.ctx.controller.click(click_pos)
                time.sleep(1)
                return self._click_confirm_after_strategy_chosen()

        log.debug(*log_nt('[Chase Mode] No level-less strategy found, using original logic...'))

        swipe_attempts = 0
        MAX_SWIPES = 3

        while swipe_attempts < MAX_SWIPES:
            log.debug(*log_nt('[Chase Mode] Starting CV pipeline analysis...'))
            frame_context = self.ctx.cv_service.run_pipeline('调查战略等级圈圈', self.last_screenshot)
            digit_context = self.ctx.cv_service.run_pipeline('调查战略等级分析', self.last_screenshot)

            if not frame_context.is_success or not frame_context.contours:
                log.debug(*log_nt('[Chase Mode] No strategy frames found, performing swipe...'))
                self._swipe_strategy_list()
                swipe_attempts += 1
                continue

            target_contour_to_click = None
            log.debug(*log_pt('[Chase Mode] Found %(p0)s strategy frames, %(p1)s level numbers. Starting matching...', len(frame_context.contours), len(digit_context.contours) if digit_context.is_success and digit_context.contours else 0))
            for frame_contour in frame_context.contours:
                frame_rect = cv2.boundingRect(frame_contour)
                found_digit_contour = None

                if digit_context.is_success and digit_context.contours:
                    for digit_contour in digit_context.contours:
                        M = cv2.moments(digit_contour)
                        if M["m00"] == 0: continue
                        center_x = int(M["m10"] / M["m00"])
                        center_y = int(M["m01"] / M["m00"])

                        if (frame_rect[0] < center_x < frame_rect[0] + frame_rect[2] and
                                frame_rect[1] < center_y < frame_rect[1] + frame_rect[3]):
                            found_digit_contour = digit_contour
                            break

                if found_digit_contour is None:
                    log.debug(*log_nt('[Chase Mode] Found a non-max level/level-less target, ready to click.'))
                    target_contour_to_click = frame_contour
                    break

            if target_contour_to_click is not None:
                M = cv2.moments(target_contour_to_click)
                center_x = int(M["m10"] / M["m00"])
                center_y = int(M["m01"] / M["m00"])
                offset_x, offset_y = frame_context.crop_offset
                click_pos = Point(center_x + offset_x, center_y + offset_y)
                log.debug(*log_pt('[Chase Mode] Click target coord: %(p0)s (relative: (%(p1)s, %(p2)s), offset: %(p3)s)', click_pos, center_x, center_y, frame_context.crop_offset))
                self.ctx.controller.click(click_pos)
                time.sleep(1)
                return self._click_confirm_after_strategy_chosen()

            log.debug(*log_nt('[Chase Mode] No selectable target on screen, performing swipe...'))
            self._swipe_strategy_list()
            self.screenshot()
            swipe_attempts += 1

        # :
        frame_context = self.ctx.cv_service.run_pipeline('调查战略等级圈圈', self.last_screenshot)
        if frame_context.is_success and frame_context.contours:
            target_contour = frame_context.contours[0]
            M = cv2.moments(target_contour)
            center_x = int(M["m10"] / M["m00"])
            center_y = int(M["m01"] / M["m00"])
            offset_x, offset_y = frame_context.crop_offset
            click_pos = Point(center_x + offset_x, center_y + offset_y)
            log.debug(*log_pt('[Chase Mode-Fallback] Click target coord: %(p0)s (relative: (%(p1)s, %(p2)s), offset: %(p3)s)', click_pos, center_x, center_y, frame_context.crop_offset))
            self.ctx.controller.click(click_pos)
            time.sleep(1)
            return self._click_confirm_after_strategy_chosen()

        return self.round_fail("追新模式失败：未找到任何可选择的调查战略")

    def _swipe_strategy_list(self) -> None:
        """
        Swipe investigation strategy list
        """
        # ,
        start = Point(self.ctx.controller.standard_width // 2, self.ctx.controller.standard_height // 2.5)
        end = start + Point(-800, 0)
        self.ctx.controller.drag_to(start=start, end=end)
        time.sleep(1)

    def _click_confirm_after_strategy_chosen(self) -> OperationRoundResult:
        """
        After selecting a strategy, click the confirm button.
        """
        ocr_result_map = self.ctx.ocr.run_ocr(self.last_screenshot)
        ocr_word_list = list(ocr_result_map.keys())
        idx = str_utils.find_best_match_by_difflib(gt(Lng.UI_OK, 'game'), ocr_word_list)
        if idx is None or idx < 0:
            return self.round_retry(status=Lng.STATUS_K_480E835943, wait=1)

        target_pos = ocr_result_map[ocr_word_list[idx]].max.center
        self.ctx.controller.click(target_pos)
        time.sleep(1)

        return self.round_wait(status='确定')

    def _choose_strategy_by_ocr(self) -> OperationRoundResult:
        """
        Select investigation strategy via OCR recognition
        """
        ocr_result_map = self.ctx.ocr.run_ocr(self.last_screenshot)
        ocr_word_list = list(ocr_result_map.keys())
        target = gt(self.ctx.lost_void.challenge_config.investigation_strategy, 'game')
        idx = str_utils.find_best_match_by_difflib(target, ocr_word_list)

        if idx is None or idx < 0:
            is_after = str_utils.is_target_after_ocr_list(
                target_cn=self.ctx.lost_void.challenge_config.investigation_strategy,
                order_cn_list=[i.strategy_name for i in self.ctx.lost_void.investigation_strategy_list],
                ocr_result_list=ocr_word_list
            )

            start = Point(self.ctx.controller.standard_width // 2, self.ctx.controller.standard_height // 2)
            end = start + Point(800 * (-1 if is_after else 1), 0)
            self.ctx.controller.drag_to(start=start, end=end)
            return self.round_retry(status=Lng.STATUS_K_A18DB2845F, wait=1)

        target_pos = ocr_result_map[ocr_word_list[idx]].max.center
        self.ctx.controller.click(target_pos)
        time.sleep(1)

        return self._click_confirm_after_strategy_chosen()

    @node_from(from_name=Lng.OP_K_4269B9A1C3)
    @operation_node(Lng.OP_K_673717061B)
    def choose_buff(self) -> OperationRoundResult:
        mission_name = self.config.mission_name
        if mission_name == '特遣调查':
            return self.round_success(status=Lng.STATUS_K_27B1504194)
        else:
            return self.round_by_click_area(
                '迷失之地-战线肃清',
                f'周期增益-{self.ctx.lost_void.challenge_config.period_buff_no}',
                success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_673717061B)
    @operation_node(Lng.UI_K_38CE27D846)
    def click_next(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(screen_name='通用-出战', area_name='按钮-下一步',
                                                 until_find_all=[('通用-出战', '按钮-出战')],
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.UI_K_38CE27D846)
    @operation_node(Lng.OP_K_2B2D841D60)
    def check_predefined_team(self) -> OperationRoundResult:
        """
        Determine if team switch is needed based on configuration
:return:
        """
        self.use_priority_agent = False
        mission_name = self.config.mission_name
        if mission_name == '特遣调查':
            # See code.
            if (self.ctx.lost_void.challenge_config.choose_team_by_priority
                    and not self.run_record.complete_task_force_with_up):
                self.ctx.lost_void.predefined_team_idx = self.get_target_team_idx_by_priority()
                if self.ctx.lost_void.predefined_team_idx != -1:
                    self.use_priority_agent = True
                    return self.round_success(status=Lng.STATUS_K_9BB994550C)

        # See code.
        if self.ctx.lost_void.challenge_config.predefined_team_idx != -1:
            self.ctx.lost_void.predefined_team_idx = self.ctx.lost_void.challenge_config.predefined_team_idx
            return self.round_success(status=Lng.STATUS_K_9BB994550C)

        return self.round_success(status=Lng.STATUS_K_990F828E57)

    def get_target_team_idx_by_priority(self) -> int:
        """
        Select the most suitable backup team based on currently recognized priority agents
:return:
        """
        best_match_team_idx: int = self.ctx.lost_void.challenge_config.predefined_team_idx  # See code.
        best_match_agent_cnt: int = 0
        for idx, team in enumerate(self.ctx.team_config.team_list):
            match_agent_cnt: int = 0
            for agent in self.priority_agent_list:
                if agent.agent_id in team.agent_id_list:
                    match_agent_cnt += 1

            if match_agent_cnt > best_match_agent_cnt:
                best_match_team_idx = idx
                best_match_agent_cnt = match_agent_cnt

        return best_match_team_idx

    @node_from(from_name=Lng.OP_K_2B2D841D60, status=Lng.STATUS_K_9BB994550C)
    @operation_node(Lng.OP_SELECT_PREDEFINED_TEAM)
    def choose_predefined_team(self) -> OperationRoundResult:
        op = ChoosePredefinedTeam(self.ctx, target_team_idx_list=[self.ctx.lost_void.predefined_team_idx])
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_2B2D841D60, status=Lng.STATUS_K_990F828E57)
    @node_from(from_name=Lng.OP_SELECT_PREDEFINED_TEAM)
    @operation_node(Lng.OP_K_8CBF72FF61)
    def deploy(self) -> OperationRoundResult:
        self.next_region_type = LostVoidRegionType.ENTRY
        op = Deploy(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_9AC16F1573, status=Lng.STATUS_K_FCE8A33B99)
    @node_from(from_name=Lng.OP_K_8CBF72FF61)
    @node_from(from_name=Lng.OP_K_4925B7882B)
    @operation_node(Lng.OP_K_683F57B496)
    def load_auto_op(self) -> OperationRoundResult:
        self.ctx.auto_battle_context.init_auto_op(
            sub_dir='auto_battle',
            op_name=self.ctx.lost_void.get_auto_op_name(),
        )
        return self.round_success()

    @node_from(from_name=Lng.OP_K_683F57B496)
    @node_from(from_name=Lng.OP_K_984E3A4C67)
    @operation_node(Lng.OP_K_984E3A4C67)
    def run_level(self) -> OperationRoundResult:
        log.info(*log_pt('Inferred floor type %(p0)s', self.next_region_type.value.value))
        op = LostVoidRunLevel(self.ctx, self.next_region_type)
        op_result = op.execute()
        if op_result.success:
            if op_result.status == LostVoidRunLevel.STATUS_NEXT_LEVEL:
                if op_result.data is not None:
                    self.next_region_type = LostVoidRegionType.from_value(op_result.data)
                else:
                    self.next_region_type = LostVoidRegionType.ENTRY
            elif op_result.status == LostVoidRunLevel.STATUS_COMPLETE:
                self.next_region_type = LostVoidRegionType.ENTRY

        return self.round_by_op_result(op_result)

    @node_from(from_name=Lng.OP_K_984E3A4C67, status=LostVoidRunLevel.STATUS_COMPLETE)
    @operation_node(Lng.OP_K_64FC211D03)
    def after_complete(self) -> OperationRoundResult:
        result = self._wait_for_lost_void_entry()
        if not result.is_success:
            return result

        self.run_record.add_complete_times()
        if self.use_priority_agent:
            self.run_record.complete_task_force_with_up = True

        return self.round_success()

    def _find_ocr_text_mr(self, ocr_result_map: dict[str, MatchResultList], target_text: str) -> MatchResult | None:
        target = gt(target_text, 'game')
        ocr_word_list = list(ocr_result_map.keys())

        idx = str_utils.find_best_match_by_difflib(target, ocr_word_list, cutoff=0.5)
        if idx is not None and idx >= 0:
            mrl = ocr_result_map[ocr_word_list[idx]]
            if mrl.max is not None:
                return mrl.max

        for ocr_word, mrl in ocr_result_map.items():
            if str_utils.find_by_lcs(target, ocr_word, percent=0.6) and mrl.max is not None:
                return mrl.max

        return None

    def _reset_entry_nav_click_cooldown(self) -> None:
        self._entry_nav_last_click_at = 0.0

    def _is_entry_nav_click_on_cooldown(self) -> bool:
        return time.monotonic() - self._entry_nav_last_click_at < self._entry_nav_click_cooldown_sec

    def _record_entry_nav_click(self) -> None:
        self._entry_nav_last_click_at = time.monotonic()

    @node_from(from_name=Lng.OP_K_D0FCF332A0, status=STATUS_ENOUGH_TIMES)
    @operation_node(Lng.OP_K_6BE8C5A027)
    def open_reward_list(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(screen_name='迷失之地-入口', area_name='按钮-悬赏委托',
                                                 until_not_find_all=[('迷失之地-入口', '按钮-悬赏委托')],
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_6BE8C5A027)
    @node_notify(when=NotifyTiming.CURRENT_DONE)
    @operation_node(Lng.OP_K_3C44AAEC7B, node_max_retry_times=2)
    def claim_all(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(screen_name='迷失之地-入口', area_name='按钮-悬赏委托-全部领取',
                                                 success_wait=1, retry_wait=0.5)

    @node_from(from_name=Lng.OP_K_3C44AAEC7B)
    @node_from(from_name=Lng.OP_K_3C44AAEC7B, success=False)
    @operation_node(Lng.OP_K_728FF4FC2F)
    def back_at_last(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.run_context.start_running()
    op = LostVoidApp(ctx, lost_void_debug=True, next_region_type = LostVoidRegionType.FRIENDLY_TALK)
    op.execute()


if __name__ == '__main__':
    __debug()

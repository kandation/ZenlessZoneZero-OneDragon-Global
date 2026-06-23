from enum import StrEnum

from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import NotifyTiming, node_notify
from one_dragon.base.operation.operation_round_result import (
    OperationRoundResult,
    OperationRoundResultEnum,
)
from one_dragon.utils import cv2_utils
from zzz_od.application.intel_board import intel_board_const
from zzz_od.application.intel_board.intel_board_config import IntelBoardConfig
from zzz_od.application.intel_board.intel_board_run_record import IntelBoardRunRecord
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.choose_predefined_team import ChoosePredefinedTeam
from zzz_od.operation.compendium.notorious_hunt_move import NotoriousHuntMove
from one_dragon.i18n import Lng


class CommissionType(StrEnum):

    EXPERT_CHALLENGE = '专业挑战室'
    NOTORIOUS_HUNT = '恶名狩猎'


class IntelBoardApp(ZApplication):
    def __init__(self, ctx: ZContext):
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=intel_board_const.APP_ID,
            op_name=intel_board_const.APP_NAME,
        )
        self.config: IntelBoardConfig = self.ctx.run_context.get_config(
            app_id=intel_board_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        self.run_record: IntelBoardRunRecord = self.run_record
        self.scroll_times: int = 0
        self.current_commission_type: CommissionType | None = None
        self.has_filtered: bool = False

    @operation_node(Lng.OP_RETURN_TO_WORLD, is_start_node=True)
    def back_to_world(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx, ensure_normal_world=True)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_RETURN_TO_WORLD)
    @operation_node(Lng.OP_K_ACBDF03210)
    def open_board(self) -> OperationRoundResult:
        if self.config.exp_grind_mode:
            if self.run_record.exp_complete:
                return self.round_success('本周期已完成')
        elif self.run_record.progress_complete:
            return self.round_success('本周期已完成')

        # 1. -
        return self.round_by_find_and_click_area(
            screen_name='大世界-普通',
            area_name='功能导览',
            success_wait=1,
            retry_wait=1
        )

    @node_from(from_name=Lng.OP_K_ACBDF03210)
    @operation_node(Lng.OP_K_946DEA2529)
    def click_board(self) -> OperationRoundResult:
        # 2. OCR
        return self.round_by_ocr_and_click(self.last_screenshot, '情报板', success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_DE5F93EB6E, success=False)
    @node_from(from_name=Lng.OP_K_F7667B411A, success=False)
    @operation_node(Lng.OP_K_BDB344096E)
    def refresh_commission(self) -> OperationRoundResult:
        self.scroll_times = 0
        if self.has_filtered:
            return self.round_by_find_and_click_area(
                screen_name='情报板', area_name='刷新按钮',
                success_wait=1, retry_wait=1
            )

        return self.round_success('未筛选')

    @node_from(from_name=Lng.OP_K_BDB344096E, status=Lng.STATUS_K_AB28533AA5)
    @operation_node(Lng.OP_K_8294E0ED39, node_max_retry_times=60)
    def open_filter(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '情报板', '点数兑换')
        if result.is_success:
            return self.round_by_click_area(
                screen_name='情报板', area_name='筛选按钮',
                success_wait=0.5, retry_wait=0.5
            )

        return self.round_retry('未找到筛选按钮', wait=1)

    @node_from(from_name=Lng.OP_K_8294E0ED39)
    @operation_node(Lng.OP_K_0F47025E40)
    def reset_filter(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('情报板', '重置按钮')
        return self.round_by_ocr_and_click(self.last_screenshot, '重置', area, success_wait=0.5, retry_wait=0.5)

    @node_from(from_name=Lng.OP_K_0F47025E40)
    @operation_node(Lng.OP_K_7302ABA8E0)
    def select_notorious_hunt(self) -> OperationRoundResult:
        search_area = self.ctx.screen_loader.get_area('情报板', '搜索区域')
        return self.round_by_ocr_and_click(self.last_screenshot, '恶名狩猎', area=search_area,
                                           success_wait=0.5, retry_wait=0.5)

    @node_from(from_name=Lng.OP_K_7302ABA8E0)
    @operation_node(Lng.OP_K_06473763BD)
    def select_expert_challenge(self) -> OperationRoundResult:
        search_area = self.ctx.screen_loader.get_area('情报板', '搜索区域')
        return self.round_by_ocr_and_click(self.last_screenshot, '专业挑战室', area=search_area,
                                           success_wait=0.5, retry_wait=0.5)

    @node_from(from_name=Lng.OP_K_06473763BD)
    @operation_node(Lng.OP_K_61D93BC29B)
    def close_filter(self) -> OperationRoundResult:
        self.has_filtered = True
        return self.round_by_click_area('情报板', '关闭筛选', success_wait=1)

    @node_from(from_name=Lng.OP_K_BDB344096E)
    @node_from(from_name=Lng.OP_K_61D93BC29B)
    @node_from(from_name=Lng.OP_K_E183C6F133, status=Lng.STATUS_K_369662B059)
    @node_from(from_name=Lng.OP_K_99CF778775)
    @operation_node(Lng.OP_K_E183C6F133)
    def find_commission(self) -> OperationRoundResult:
        # OCR   y
        commission_values = {e.value for e in CommissionType}
        ocr_results = self.ctx.ocr.ocr(self.last_screenshot)
        all_commissions = [(result.data, result.rect) for result in ocr_results
                          if result.data in commission_values]
        all_commissions.sort(key=lambda x: x[1].y1)

        # star （）
        stars_template = self.ctx.tm.match_template(
            source=self.last_screenshot,
            template_sub_dir='intel_board',
            template_id='Star',
            threshold=0.8,
            only_best=False,
        )
        stars_list = [match_result.rect for match_result in stars_template]

        # star  x
        expand_pixel = 30
        valid_commissions = [
            (text, rect) for text, rect in all_commissions
            if not any(
                rect.x1 < star_rect.x1 + star_rect.width + expand_pixel
                and star_rect.x1 < rect.x1 + rect.width
                for star_rect in stars_list
            )
        ]

        # See code.
        if valid_commissions:
            selected_text, selected_rect = valid_commissions[0]
            self.ctx.controller.click(selected_rect.center)
            self.current_commission_type = CommissionType(selected_text)
            return self.round_success()

        # See code.
        if self.scroll_times >= 5:
            return self.round_success(status=Lng.STATUS_K_9A1F688F57)

        self.scroll_times += 1
        self.scroll_area('情报板', '搜索区域')
        return self.round_wait(status='翻页', wait=1)

    @node_from(from_name=Lng.OP_K_E183C6F133)
    @operation_node(Lng.OP_K_F7667B411A)
    def accept_commission(self) -> OperationRoundResult:

        return self.round_by_ocr_and_click_with_action(
            target_action_list=[
                ('接取委托', OperationRoundResultEnum.WAIT),
                ('前往', OperationRoundResultEnum.WAIT),
                ('委托代行中', OperationRoundResultEnum.SUCCESS),
            ],
            success_wait=0.5,
            wait_wait=0.5,
            retry_wait=0.5,
        )

    @node_from(from_name=Lng.OP_K_F7667B411A)
    @operation_node(Lng.UI_K_38CE27D846)
    def next_step(self) -> OperationRoundResult:
        # 7.
        result = self.round_by_ocr(self.last_screenshot, '预备编队')
        if result.is_success:
            return self.round_success()

        result = self.round_by_ocr(self.last_screenshot, '接取失败', lcs_percent=0.75)
        if result.is_success:
            return self.round_success('接取失败')

        return self.round_by_ocr_and_click_with_action(
            target_action_list=[
                ('下一步', OperationRoundResultEnum.WAIT),
                ('无报酬模式', OperationRoundResultEnum.WAIT),
            ],
            wait_wait=1,
            retry_wait=1
        )

    @node_from(from_name=Lng.UI_K_38CE27D846, status=Lng.OP_K_99CF778775)
    @operation_node(Lng.OP_K_99CF778775)
    def accept_failed(self) -> OperationRoundResult:
        return self.round_by_ocr_and_click(self.last_screenshot, '确认')

    @node_from(from_name=Lng.UI_K_38CE27D846)
    @operation_node(Lng.OP_SELECT_PREDEFINED_TEAM)
    def choose_predefined_team(self) -> OperationRoundResult:
        # 8.
        if self.config.predefined_team_idx == -1:
            return self.round_success('无需选择预备编队')
        op = ChoosePredefinedTeam(self.ctx, [self.config.predefined_team_idx])
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_SELECT_PREDEFINED_TEAM)
    @operation_node(Lng.OP_K_7E493F83AC)
    def click_deploy(self) -> OperationRoundResult:
        # 9.
        return self.round_by_ocr_and_click(self.last_screenshot, '出战', success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_7E493F83AC)
    @operation_node(Lng.OP_K_F24227C64C)
    def click_commission_agent(self) -> OperationRoundResult:
        # （）
        result = self.round_by_ocr(self.last_screenshot, '委托代行中')
        if result.is_success:
            return self.round_by_ocr_and_click(self.last_screenshot, '确认')
        return self.round_success('无弹窗')

    @node_from(from_name=Lng.OP_K_F24227C64C)
    @operation_node(Lng.OP_K_F7FF5E031D)
    def init_auto_battle(self) -> OperationRoundResult:
        # 10.
        if self.config.predefined_team_idx == -1:
            auto_battle = self.config.auto_battle_config
        else:
            team_list = self.ctx.team_config.team_list
            auto_battle = team_list[self.config.predefined_team_idx].auto_battle
        self.ctx.auto_battle_context.init_auto_op(op_name=auto_battle)
        return self.round_success()

    @node_from(from_name=Lng.OP_K_F7FF5E031D)
    @operation_node(Lng.OP_K_5833503D4F, node_max_retry_times=60)
    def wait_battle_screen(self) -> OperationRoundResult:
        # 11.
        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-普通攻击')
        if result.is_success:
            return self.round_success()

        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-交互')
        if result.is_success:
            return self.round_success()

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_5833503D4F)
    @operation_node(Lng.OP_K_8407102286)
    def pre_battle_move(self) -> OperationRoundResult:
        # 12.
        if self.current_commission_type == CommissionType.NOTORIOUS_HUNT:
            op = NotoriousHuntMove(self.ctx, 3)
            return self.round_by_op_result(op.execute())
        else:
            # expert_challenge:
            self.ctx.controller.move_w(press=True, press_time=1.5, release=True)
            return self.round_success()

    @node_from(from_name=Lng.OP_K_8407102286)
    @operation_node(Lng.OP_K_B904AB875C)
    def start_auto_battle(self) -> OperationRoundResult:
        # 13.
        self.ctx.auto_battle_context.start_auto_battle()
        return self.round_success()

    @node_from(from_name=Lng.OP_K_B904AB875C)
    @operation_node(Lng.OP_K_A38480DC57, mute=True, timeout_seconds=600)
    def auto_battle(self) -> OperationRoundResult:
        if self.ctx.auto_battle_context.last_check_end_result is not None:
            self.ctx.auto_battle_context.stop_auto_battle()
            return self.round_success(status=self.ctx.auto_battle_context.last_check_end_result)

        self.ctx.auto_battle_context.check_battle_state(
            self.last_screenshot, self.last_screenshot_time,
            check_battle_end_normal_result=True,
        )

        return self.round_wait(wait=self.ctx.battle_assistant_config.screenshot_interval)

    @node_from(from_name=Lng.OP_K_A38480DC57)
    @node_from(from_name=Lng.OP_K_79A5860F40)
    @operation_node(Lng.OP_K_80E252FC70)
    def check_back_to_list(self) -> OperationRoundResult:
        result = self.round_by_ocr(self.last_screenshot, '周期内可获取')
        if result.is_success:
            if self.current_commission_type == CommissionType.EXPERT_CHALLENGE:
                self.run_record.expert_challenge_count += 1
            elif self.current_commission_type == CommissionType.NOTORIOUS_HUNT:
                self.run_record.notorious_hunt_count += 1
            self.current_commission_type = None
            return self.round_success('结算完成')
        return self.round_fail('未回到列表')

    @node_from(from_name=Lng.OP_K_80E252FC70, success=False)
    @operation_node(Lng.OP_K_79A5860F40, node_max_retry_times=60)
    def click_settlement_button(self) -> OperationRoundResult:
        result = self.round_by_ocr_and_click_with_action(
            target_action_list=[
                ('完成', OperationRoundResultEnum.WAIT),
                ('下一步', OperationRoundResultEnum.WAIT),
                ('确认', OperationRoundResultEnum.WAIT),
            ],
            wait_wait=1,
            retry_wait=1,
        )
        if result.result != OperationRoundResultEnum.RETRY:
            return self.round_success(result.status, wait=1)
        return result

    @node_from(from_name=Lng.OP_K_80E252FC70)
    @node_from(from_name=Lng.OP_K_946DEA2529)
    @operation_node(Lng.OP_K_DE5F93EB6E)
    def check_progress(self) -> OperationRoundResult:
        # ：
        if self.config.exp_grind_mode and self.run_record.exp_complete:
            return self.round_success('完成')

        # OCR
        rect = self.ctx.screen_loader.get_area('情报板', '进度文本').rect
        screen = self.last_screenshot
        part = cv2_utils.crop_image_only(screen, rect)
        ocr_result = self.ctx.ocr.run_ocr_single_line(part)

        current = 0
        try:
            normalized = ocr_result.replace('／', '/')
            clean_text = ''.join([c for c in normalized if c.isdigit() or c == '/'])
            if '/' in clean_text:
                current = int(clean_text.split('/')[0])

                if not self.config.exp_grind_mode:
                    # ：
                    if current >= 1000:
                        self.run_record.progress_complete = True
                        return self.round_success('完成')
        except (ValueError, IndexError) as e:
            return self.round_fail(f'解析进度文本失败: {ocr_result}, 错误: {e}')

        # ：0，
        if self.config.exp_grind_mode:
            if (self.run_record.notorious_hunt_count == 0
                    and self.run_record.expert_challenge_count == 0
                    and self.run_record.base_exp == 0
                    and current > 0):
                # 70=250，
                self.run_record.base_exp = ((current + 69) // 70) * 250
                if self.run_record.exp_complete:
                    return self.round_success('完成')

        return self.round_fail('继续')

    @node_from(from_name=Lng.OP_K_ACBDF03210, status=Lng.STATUS_K_6D8F968AE5)
    @node_from(from_name=Lng.OP_K_DE5F93EB6E)
    @node_from(from_name=Lng.OP_K_E183C6F133, status=Lng.STATUS_K_9A1F688F57)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_27DE27B8C1)
    def finish_processing(self) -> OperationRoundResult:
        status = (f'完成 恶名狩猎: {self.run_record.notorious_hunt_count}, '
                 f'专业挑战室: {self.run_record.expert_challenge_count}, '
                 f'累计经验: {self.run_record.total_exp}')

        return self.round_success(status)

    def handle_pause(self, e=None):
        self.ctx.auto_battle_context.stop_auto_battle()

    def handle_resume(self, e=None):
        if self.current_node.node is not None and self.current_node.node.cn == '战斗中':
            self.ctx.auto_battle_context.resume_auto_battle()


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.run_context.start_running()
    app = IntelBoardApp(ctx)
    app.execute()

if __name__ == '__main__':
    __debug()

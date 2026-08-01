import time
from typing import ClassVar

from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import node_notify, NotifyTiming
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from zzz_od.application.hollow_zero.withered_domain import withered_domain_const
from zzz_od.application.hollow_zero.withered_domain.withered_domain_config import WitheredDomainConfig
from zzz_od.application.hollow_zero.withered_domain.withered_domain_run_record import WitheredDomainRunRecord
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.hollow_zero.event import hollow_event_utils
from zzz_od.hollow_zero.game_data.hollow_zero_event import HollowZeroSpecialEvent
from zzz_od.hollow_zero.hollow_runner import HollowRunner
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.compendium.tp_by_compendium import TransportByCompendium
from zzz_od.operation.deploy import Deploy
from zzz_od.screen_area.screen_normal_world import ScreenNormalWorldEnum
from one_dragon.i18n import Lng


class WitheredDomainApp(ZApplication):

    STATUS_IN_HOLLOW: ClassVar[str] = '在空洞内'
    STATUS_NO_REWARD: ClassVar[str] = '无奖励可领取'
    STATUS_TIMES_FINISHED: ClassVar[str] = '已完成基本次数'
    STATUS_NO_EVAL_POINT: ClassVar[str] = '已完成刷取业绩'

    def __init__(self, ctx: ZContext):
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=withered_domain_const.APP_ID,
            op_name=withered_domain_const.APP_NAME,
        )
        self.config: WitheredDomainConfig = self.ctx.run_context.get_config(
            app_id=withered_domain_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        self.run_record: WitheredDomainRunRecord = self.ctx.run_context.get_run_record(
            instance_idx=self.ctx.current_instance_idx,
            app_id=withered_domain_const.APP_ID,
        )

        self.mission_name: str = '内部'
        self.mission_type_name: str = '旧都列车'
        self.level: int = 1
        self.phase: int = 1

    def handle_init(self):
        self.ctx.withered_domain.init_before_run()
        mission_name = self.config.mission_name
        idx = mission_name.find('-')
        if idx != -1:
            self.mission_name = mission_name
            self.mission_type_name = mission_name[:idx]
        else:
            self.mission_name = mission_name
            self.mission_type_name = mission_name

    @operation_node(Lng.OP_K_488C2E0D90, is_start_node=True)
    def check_first_screen(self) -> OperationRoundResult:
        event_name = hollow_event_utils.check_screen(self.ctx, self.last_screenshot, set())
        # ：，（）
        if (event_name is not None
                and event_name not in [
                    HollowZeroSpecialEvent.OLD_CAPITAL.value.event_name,  # See code.
                ]):
            self.level = -1
            self.phase = -1
            return self.round_success(WitheredDomainApp.STATUS_IN_HOLLOW)

        screen_name, _ = self.check_screen_with_can_go(self.last_screenshot, '零号空洞-入口')
        # ：，
        if screen_name == '零号空洞-入口':
            return self.round_success('零号空洞-入口')

        # ；
        can_go = self.check_current_can_go('快捷手册-作战')
        if can_go:
            return self.round_success('可前往快捷手册')

        return self.round_success('未识别初始画面', wait=1)

    @node_from(from_name=Lng.OP_K_488C2E0D90, status=Lng.STATUS_K_EF7C18CE86)
    @node_from(from_name=Lng.OP_K_488C2E0D90, status=Lng.STATUS_K_AE73C7D6FB)
    @operation_node(Lng.OP_K_0C2B34D626)
    def tp(self) -> OperationRoundResult:
        op = TransportByCompendium(self.ctx,
                                   '作战',
                                   '零号空洞',
                                   '枯萎之都')
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_0C2B34D626)
    @node_from(from_name=Lng.OP_K_488C2E0D90, status=Lng.STATUS_K_DE8B7B2250)
    @node_from(from_name=Lng.OP_K_137FAC623E)
    @operation_node(Lng.OP_K_B2C8FAD7A3, node_max_retry_times=20)
    def wait_entry_loading(self) -> OperationRoundResult:
        return self.round_by_find_area(self.last_screenshot, '零号空洞-入口', '街区', retry_wait=1)

    @node_from(from_name=Lng.OP_K_B2C8FAD7A3)
    @operation_node(Lng.OP_K_7CBC7FC245)
    def choose_mission_type(self) -> OperationRoundResult:
        if (self.run_record.is_finished_by_week()
            or self.run_record.is_finished_by_day()):
            return self.round_success(WitheredDomainApp.STATUS_TIMES_FINISHED)

        result = self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-入口', '下一步')
        if result.is_success:
            return self.round_success(result.status)

        return self.round_by_ocr_and_click(self.last_screenshot, self.mission_type_name,
                                           success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_7CBC7FC245)
    @operation_node(Lng.OP_K_98C426B4C2)
    def choose_mission(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('零号空洞-入口', '副本列表')
        return self.round_by_ocr_and_click(self.last_screenshot, self.mission_name, area=area,
                                           success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_7CBC7FC245, status=Lng.UI_K_38CE27D846)
    @node_from(from_name=Lng.OP_K_98C426B4C2)
    @operation_node(Lng.UI_K_38CE27D846)
    def click_next(self) -> OperationRoundResult:
        result = self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-入口', '下一步')
        if result.is_success:
            time.sleep(0.5)
            self.ctx.controller.mouse_move(ScreenNormalWorldEnum.UID.value.center)  # See code.
            return self.round_wait(result.status, wait=0.5)

        result = self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-入口', '行动中-确认')
        if result.is_success:
            return self.round_wait(wait=1)

        result = self.round_by_find_area(self.last_screenshot, '零号空洞-入口', '出战')
        if result.is_success:
            return self.round_success(result.status, wait=1)

        result = self.round_by_find_and_click_area(self.last_screenshot, '零号空洞-入口', '继续-确认')
        if result.is_success:
            self.level = -1
            self.phase = -1
            return self.round_success(result.status, wait=1)

        return self.round_retry(wait=1)

    @node_from(from_name=Lng.UI_K_38CE27D846, status=Lng.OP_K_8CBF72FF61)
    @operation_node(Lng.OP_K_8CBF72FF61)
    def deploy(self) -> OperationRoundResult:
        op = Deploy(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_488C2E0D90, status=STATUS_IN_HOLLOW)  # See code.
    @node_from(from_name=Lng.UI_K_38CE27D846, status=Lng.STATUS_K_EDF44ACA23)
    @node_from(from_name=Lng.OP_K_8CBF72FF61)
    @operation_node(Lng.OP_K_137FAC623E)
    def auto_run(self) -> OperationRoundResult:
        try:
            self.ctx.withered_domain.init_before_hollow_start(self.mission_type_name, self.mission_name, self.level, self.phase)
        except Exception:
            log.error(*log_nt('Model loading failed'), exc_info=True)
            return self.round_fail('模型加载失败 请重新下载模型')
        op = HollowRunner(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_7CBC7FC245, status=STATUS_TIMES_FINISHED)
    @operation_node(Lng.OP_K_8BF32762CE, node_max_retry_times=20)
    def wait_back_loading(self) -> OperationRoundResult:
        return self.round_by_find_area(self.last_screenshot, '零号空洞-入口', '街区', retry_wait=1)

    @node_from(from_name=Lng.OP_K_8BF32762CE)
    @node_notify(when=NotifyTiming.PREVIOUS_DONE)
    @operation_node(Lng.UI_K_769D88E425)
    def finish(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())


def __debug():
    ctx = ZContext()
    ctx.init()
    op = WitheredDomainApp(ctx)
    op.execute()


if __name__ == '__main__':
    __debug()

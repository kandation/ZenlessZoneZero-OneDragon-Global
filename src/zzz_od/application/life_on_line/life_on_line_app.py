import time
from typing import ClassVar

from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import NotifyTiming, node_notify
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import cv2_utils
from zzz_od.application.life_on_line import life_on_line_const
from zzz_od.application.life_on_line.life_on_line_config import LifeOnLineConfig
from zzz_od.application.life_on_line.life_on_line_run_record import LifeOnLineRunRecord
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.hdd.enter_hdd_mission import EnterHddMission
from zzz_od.operation.key_sim_runner import KeySimRunner
from zzz_od.operation.transport import Transport
from zzz_od.operation.wait_normal_world import WaitNormalWorld
from one_dragon.i18n import Lng


class LifeOnLineApp(ZApplication):

    """真·拿命验收:第二章间章的 HDD 战斗委托,可重复挑战;主要用于推进/跳过游戏时间(过夜)。进入战斗、单次很快(默认按次数重复)。"""

    STATUS_TIMES_FINISHED: ClassVar[str] = '完成指定次数'
    STATUS_CONTINUE: ClassVar[str] = '继续'
    STATUS_CONTINUE_OVER_NIGHT: ClassVar[str] = '过夜后继续'


    def __init__(self, ctx: ZContext):
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=life_on_line_const.APP_ID,
            op_name=life_on_line_const.APP_NAME,
        )
        self.config: LifeOnLineConfig = self.ctx.run_context.get_config(
            app_id=life_on_line_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        self.run_record: LifeOnLineRunRecord = self.ctx.run_context.get_run_record(
            instance_idx=self.ctx.current_instance_idx,
            app_id=life_on_line_const.APP_ID,
        )
        self.is_over_night: bool = False  # See code.
        self.chosen_team: bool = False  # See code.

    @operation_node(Lng.OP_TELEPORT, is_start_node=True)
    def tp(self) -> OperationRoundResult:
        op = Transport(self.ctx, '录像店', 'HDD')
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_TELEPORT)
    @operation_node(Lng.OP_K_B7B8AC1874)
    def wait_world(self) -> OperationRoundResult:
        op = WaitNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_B7B8AC1874)
    @node_from(from_name=Lng.OP_K_1B9BECA193, status=STATUS_CONTINUE_OVER_NIGHT)
    @operation_node(Lng.OP_INTERACT)
    def interact(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, 'HDD', '街区')
        if result.is_success:
            return self.round_success()

        self.ctx.controller.interact(press=True, press_time=0.2, release=True)
        time.sleep(1)

        return self.round_wait()

    @node_from(from_name=Lng.OP_INTERACT)
    @node_from(from_name=Lng.OP_K_1B9BECA193, status=STATUS_CONTINUE)
    @operation_node(Lng.OP_K_85A8E126B9)
    def enter_mission(self) -> OperationRoundResult:
        target_team_idx: int = self.config.predefined_team_idx
        if self.chosen_team:  # 1
            target_team_idx = -1
        op = EnterHddMission(self.ctx, '第二章间章', '战斗委托', '作战真拿命验收',
                             target_team_idx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_85A8E126B9)
    @operation_node(Lng.OP_K_5833503D4F, node_max_retry_times=60)
    def wait_battle_screen(self) -> OperationRoundResult:
        self.chosen_team = True
        return self.round_by_find_area(self.last_screenshot, '战斗画面', '按键-普通攻击',
                                       retry_wait=0.5)

    @node_from(from_name=Lng.OP_K_5833503D4F)
    @operation_node(Lng.OP_SIMULATE_KEY)
    def run_key_sim(self) -> OperationRoundResult:
        op = KeySimRunner(self.ctx, '真拿命验收')
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_SIMULATE_KEY)
    @operation_node(Lng.OP_K_6270C5D98F, node_max_retry_times=10)
    def interact_after_mission(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '真拿命验收', '对话人')
        if result.is_success:
            return self.round_success()

        self.ctx.controller.interact(press=True, press_time=0.2, release=True)

        return self.round_retry(wait=1)

    @node_from(from_name=Lng.OP_K_6270C5D98F)
    @operation_node(Lng.OP_K_85936242FC, node_max_retry_times=30)
    def talk_after_mission(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '战斗画面', '战斗结果-完成')
        if result.is_success:
            return self.round_success(wait=1)

        # See code.
        area = self.ctx.screen_loader.get_area('真拿命验收', '对话选项')
        ocr_result_map = self.ctx.ocr.crop_and_run_ocr(self.last_screenshot, area.rect)
        for ocr_result, mrl in ocr_result_map.items():
            to_click = mrl.max.center + area.left_top
            self.ctx.controller.click(to_click)
            return self.round_wait(status=ocr_result, wait=1)

        # See code.
        self.round_by_click_area('菜单', '返回')

        return self.round_retry(wait=1)

    @node_from(from_name=Lng.OP_K_85936242FC)
    @operation_node(Lng.UI_K_769D88E425, node_max_retry_times=60)
    def click_finished(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, 'HDD', '街区')
        if result.is_success:
            self.is_over_night = False
            self.run_record.add_times()
            return self.round_success(result.status)

        # See code.
        result = self.round_by_find_and_click_area(self.last_screenshot, '战斗画面', '战斗结果-完成')
        if result.is_success:
            return self.round_wait(result.status, wait=0.5)

        # See code.
        op = WaitNormalWorld(self.ctx, check_once=True)
        result = self.round_by_op_result(op.execute())
        if result.is_success:
            self.is_over_night = True
            self.run_record.add_times()
            return self.round_success(result.status)

        self.round_by_click_area('HDD', '空白')

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.UI_K_769D88E425)
    @node_from(from_name=Lng.OP_K_512BF3B3EA)
    @operation_node(Lng.OP_K_1B9BECA193)
    def check_times(self) -> OperationRoundResult:
        self.run_record.check_and_update_status()
        if self.run_record.is_finished_by_times():
            return self.round_success(LifeOnLineApp.STATUS_TIMES_FINISHED)
        else:
            if self.is_over_night:
                return self.round_success(LifeOnLineApp.STATUS_CONTINUE_OVER_NIGHT)
            else:
                return self.round_success(LifeOnLineApp.STATUS_CONTINUE)

    @node_from(from_name=Lng.OP_K_1B9BECA193, status=STATUS_TIMES_FINISHED)
    @node_notify(when=NotifyTiming.PREVIOUS_DONE)
    @operation_node(Lng.OP_RETURN_TO_WORLD)
    def back_to_world(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_6270C5D98F, success=False)
    @operation_node(Lng.OP_K_DCBF41C7A4)
    def fail_to_interact(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '恶名狩猎', '退出战斗')
        if result.is_success:
            return self.round_success(wait=1)  # See code.

        result = self.round_by_click_area('战斗画面', '菜单')
        if result.is_success:
            return self.round_wait(result.status, wait=2)
        else:
            return self.round_fail(result.status)

    @node_from(from_name=Lng.OP_K_DCBF41C7A4)
    @operation_node(Lng.OP_K_2C2394DED2)
    def click_exit_battle(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '恶名狩猎', '退出战斗',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_2C2394DED2)
    @operation_node(Lng.OP_K_512BF3B3EA)
    def click_exit_battle_confirm(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '恶名狩猎', '退出战斗-确认',
                                                 success_wait=5, retry_wait=1)


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.run_context.start_running()
    app = LifeOnLineApp(ctx)
    app.execute()

if __name__ == '__main__':
    __debug()

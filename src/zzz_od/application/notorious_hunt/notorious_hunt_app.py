from typing import ClassVar

from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import NotifyTiming, node_notify
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from zzz_od.application.charge_plan.charge_plan_config import ChargePlanItem
from zzz_od.application.notorious_hunt import notorious_hunt_const
from zzz_od.application.notorious_hunt.notorious_hunt_config import NotoriousHuntConfig
from zzz_od.application.notorious_hunt.notorious_hunt_run_record import (
    NotoriousHuntRunRecord,
)
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.challenge_mission.check_next_after_battle import (
    ChooseNextOrFinishAfterBattle,
)
from zzz_od.operation.compendium.notorious_hunt import NotoriousHunt
from zzz_od.operation.compendium.tp_by_compendium import TransportByCompendium
from one_dragon.i18n import Lng


class NotoriousHuntApp(ZApplication):

    STATUS_NO_PLAN: ClassVar[str] = '未配置恶名狩猎计划'
    STATUS_ROUND_FINISHED: ClassVar[str] = '本轮计划已完成'

    def __init__(self, ctx: ZContext):
        """
        Notorious Hunt
        """
        ZApplication.__init__(
            self,
            ctx=ctx, app_id=notorious_hunt_const.APP_ID,
            op_name=notorious_hunt_const.APP_NAME,
        )

        self.config: NotoriousHuntConfig = self.ctx.run_context.get_config(
            app_id=notorious_hunt_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        self.run_record: NotoriousHuntRunRecord = self.ctx.run_context.get_run_record(
            app_id=notorious_hunt_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
        )

    def handle_init(self) -> None:
        """
        Initialization before execution, implemented by subclasses
        Note that initialization should be comprehensive for easy reuse of a command
        """
        self.next_plan: ChargePlanItem | None = None
        self.last_tried_plan: ChargePlanItem | None = None

    @operation_node(Lng.OP_K_732FC383D6, is_start_node=True)
    def start_hunt(self) -> OperationRoundResult:
        # See code.
        self.last_tried_plan = None
        for plan in self.config.plan_list:
            plan.skipped = False
        return self.round_success()

    @node_from(from_name=Lng.OP_K_732FC383D6)
    @node_from(from_name=Lng.OP_K_88FA853EC9)
    @node_from(from_name=Lng.OP_K_63AFB80165)
    @operation_node(Lng.OP_K_AEBE6DCF46)
    def find_next_plan(self) -> OperationRoundResult:
        if len(self.config.plan_list) == 0:
            return self.round_success(NotoriousHuntApp.STATUS_NO_PLAN)

        # ：，
        if self.config.all_plan_finished():
            if self.config.loop:
                self.last_tried_plan = None
                self.config.reset_plans()
            else:
                return self.round_success(NotoriousHuntApp.STATUS_ROUND_FINISHED)

        self.next_plan = self.config.get_next_plan(self.last_tried_plan)
        if self.next_plan is None:
            return self.round_success(NotoriousHuntApp.STATUS_ROUND_FINISHED)
        return self.round_success()

    @node_from(from_name=Lng.OP_K_AEBE6DCF46)
    @operation_node(Lng.OP_TELEPORT)
    def transport(self) -> OperationRoundResult:
        op = TransportByCompendium(self.ctx,
                                   self.next_plan.tab_name,
                                   self.next_plan.category_name,
                                   self.next_plan.mission_type_name)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_TELEPORT, success=False, status=Lng.STATUS_K_E35A27C08C)
    @node_from(from_name=Lng.OP_K_2EA890D436, status=ChooseNextOrFinishAfterBattle.STATUS_AGENT_PLAN_FINISHED)
    @operation_node(Lng.OP_K_88FA853EC9)
    def skip_plan_or_finish(self) -> OperationRoundResult:
        # ，/
        self.next_plan.skipped = True
        self.last_tried_plan = self.next_plan
        return self.round_success()

    @node_from(from_name=Lng.OP_TELEPORT)
    @operation_node(Lng.OP_K_2EA890D436)
    def notorious_hunt(self) -> OperationRoundResult:
        op = NotoriousHunt(self.ctx, self.next_plan, use_charge_power=False)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_2EA890D436, success=True)
    @node_from(from_name=Lng.OP_K_2EA890D436, success=False)
    @operation_node(Lng.OP_K_63AFB80165)
    def check_left_times(self) -> OperationRoundResult:
        if self.run_record.left_times == 0:
            return self.round_success(NotoriousHunt.STATUS_NO_LEFT_TIMES)

        if self.previous_node.is_success:
            # ，
            self.last_tried_plan = None
        else:
            # ：，
            self.next_plan.skipped = True
            self.last_tried_plan = self.next_plan
        return self.round_success()

    @node_from(from_name=Lng.OP_K_63AFB80165, status=NotoriousHunt.STATUS_NO_LEFT_TIMES)
    @node_from(from_name=Lng.OP_K_2EA890D436, status=NotoriousHunt.STATUS_NO_LEFT_TIMES)
    @node_from(from_name=Lng.OP_K_AEBE6DCF46, status=STATUS_NO_PLAN)
    @node_from(from_name=Lng.OP_K_AEBE6DCF46, status=STATUS_ROUND_FINISHED)
    @operation_node(Lng.OP_K_95DB3C1E0D)
    def click_reward_entry(self) -> OperationRoundResult:
        return self.round_by_click_area(
            '恶名狩猎', '奖励入口',
            success_wait=1, retry_wait=1
        )

    @node_from(from_name=Lng.OP_K_95DB3C1E0D)
    @node_notify(when=NotifyTiming.CURRENT_DONE)
    @operation_node(Lng.OP_K_3C44AAEC7B, node_max_retry_times=2)
    def claim_all(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(
            self.last_screenshot, '恶名狩猎', '全部领取',
            success_wait=1, retry_wait=0.5
        )

    @node_from(from_name=Lng.OP_K_95DB3C1E0D, success=False)
    @node_from(from_name=Lng.OP_K_3C44AAEC7B)
    @node_from(from_name=Lng.OP_K_3C44AAEC7B, success=False)
    @operation_node(Lng.OP_RETURN_TO_WORLD)
    def back_to_world(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

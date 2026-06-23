from typing import ClassVar

from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.application.charge_plan import charge_plan_const
from zzz_od.application.charge_plan.charge_plan_config import ChargePlanConfig
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.restore_charge import RestoreCharge
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class ChooseNextOrFinishAfterBattle(ZOperation):

    STATUS_AGENT_PLAN_FINISHED: ClassVar[str] = '特训目标已达成'

    def __init__(self, ctx: ZContext, try_next: bool, is_agent_plan: bool = False) -> None:
        """
        On the battle result screen, try to click [Try Again] or [End].
        :param ctx: context
        :param try_next: whether to attempt clicking next
        :param is_agent_plan: whether currently is agent plan training (for determining if completed)
        """
        ZOperation.__init__(self, ctx, op_name=gt(Lng.OP_K_308E6C59D1))
        self.try_next: bool = try_next
        self.is_agent_plan: bool = is_agent_plan

    @node_from(from_name=Lng.OP_K_AE21163420, status=Lng.STATUS_K_5D354BA5B2)
    @operation_node(Lng.OP_K_C1172D9A8E, is_start_node=True)
    def check_next(self) -> OperationRoundResult:
        # ()“”
        if self.try_next and self.is_agent_plan:
            result = self.round_by_find_area(self.last_screenshot, '战斗画面', '战斗结果-已达成')
            if result.is_success:
                result = self.round_by_find_and_click_area(self.last_screenshot, '战斗画面', '战斗结果-完成',
                                                           success_wait=5, retry_wait=1)
                if result.is_success:
                    return self.round_success(status=ChooseNextOrFinishAfterBattle.STATUS_AGENT_PLAN_FINISHED)
                return result

        if self.try_next:
            result = self.round_by_find_and_click_area(self.last_screenshot, '战斗画面', '战斗结果-再来一次',
                                                       success_wait=1, retry_wait=1)
            if result.is_success:
                return result

        return self.round_by_find_and_click_area(self.last_screenshot, '战斗画面', '战斗结果-完成',
                                                 success_wait=5, retry_wait=1)

    @node_from(from_name=Lng.OP_K_C1172D9A8E, status=Lng.STATUS_K_38FB26B404)
    @operation_node(Lng.OP_K_AE21163420)
    def restore_charge(self) -> OperationRoundResult:
        # See code.
        result = self.round_by_find_area(self.last_screenshot, '恢复电量', '标题-恢复电量')
        if not result.is_success:
            # ，“”
            return self.round_success(status=Lng.STATUS_K_38FB26B404)

        config: ChargePlanConfig = self.ctx.run_context.get_config(
            app_id=charge_plan_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        if config.is_restore_charge_enabled:
            op = RestoreCharge(self.ctx)
            op.is_after_battle_retry = True
            op_result = op.execute()
            if not op_result.success:
                return self.round_by_op_result(op_result)
            self.try_next = op_result.status == RestoreCharge.STATUS_RESTORE_SUCCESS
        else:
            self.try_next = False

        # “”； try_next ，“”
        return self.round_success(status=Lng.STATUS_K_5D354BA5B2, wait=0.5)

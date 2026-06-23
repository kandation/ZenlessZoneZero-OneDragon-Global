from typing import List, Optional

from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.application.hollow_zero.withered_domain import withered_domain_const
from zzz_od.application.hollow_zero.withered_domain.withered_domain_run_record import WitheredDomainRunRecord
from zzz_od.context.zzz_context import ZContext
from zzz_od.hollow_zero.event import hollow_event_utils
from zzz_od.hollow_zero.event.event_ocr_result_handler import EventOcrResultHandler
from zzz_od.hollow_zero.game_data.hollow_zero_event import HollowZeroSpecialEvent
from zzz_od.hollow_zero.hollow_battle import HollowBattle
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class CriticalStage(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        确定出现事件后调用
        :param ctx:
        """
        ZOperation.__init__(
            self, ctx,
            op_name=gt(Lng.GAME_K_C4590777F8, 'game')
        )

        self.run_record: Optional[WitheredDomainRunRecord] = self.ctx.run_context.get_run_record(
            instance_idx=self.ctx.current_instance_idx,
            app_id=withered_domain_const.APP_ID,
        )

        self._handlers: List[EventOcrResultHandler] = [
            EventOcrResultHandler(HollowZeroSpecialEvent.CRITICAL_STAGE_ENTRY.value.event_name),
            EventOcrResultHandler(HollowZeroSpecialEvent.CRITICAL_STAGE_ENTRY_2.value.event_name),
        ]

    @operation_node(Lng.OP_K_0508FF47CA, is_start_node=True)
    def check_screen(self) -> OperationRoundResult:
        return hollow_event_utils.check_event_text_and_run(self, self.last_screenshot, self._handlers)

    @node_from(from_name=Lng.OP_K_0508FF47CA, status=HollowZeroSpecialEvent.CRITICAL_STAGE_ENTRY.value.event_name)
    @node_from(from_name=Lng.OP_K_0508FF47CA, status=HollowZeroSpecialEvent.CRITICAL_STAGE_ENTRY_2.value.event_name)
    @operation_node(Lng.UI_AUTO_BATTLE)
    def load_auto_op(self) -> OperationRoundResult:
        op = HollowBattle(self.ctx, is_critical_stage=True)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.UI_AUTO_BATTLE, status=Lng.STATUS_K_03D54467D2)
    @operation_node(Lng.OP_K_A1BA1C72CB)
    def add_times(self) -> OperationRoundResult:
        self.run_record.add_times()
        return self.round_success()

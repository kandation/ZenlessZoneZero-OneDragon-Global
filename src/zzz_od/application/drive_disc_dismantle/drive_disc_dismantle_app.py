from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import NotifyTiming, node_notify
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from zzz_od.application.drive_disc_dismantle import drive_disc_dismantle_const
from zzz_od.application.drive_disc_dismantle.drive_disc_dismantle_config import (
    DriveDiscDismantleConfig,
)
from zzz_od.application.drive_disc_dismantle.drive_disc_dismantle_run_record import (
    DriveDiscDismantleRunRecord,
)
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from one_dragon.i18n import Lng


class DriveDiscDismantleApp(ZApplication):

    """驱动盘分解:按配置批量分解驱动盘。销毁道具(不可逆),务必核对配置。"""

    def __init__(self, ctx: ZContext):
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=drive_disc_dismantle_const.APP_ID,
            op_name=drive_disc_dismantle_const.APP_NAME,
        )

        self.config: DriveDiscDismantleConfig = self.ctx.run_context.get_config(
            app_id=drive_disc_dismantle_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        self.run_record: DriveDiscDismantleRunRecord = self.ctx.run_context.get_run_record(
            instance_idx=self.ctx.current_instance_idx,
            app_id=drive_disc_dismantle_const.APP_ID,
        )

    @operation_node(Lng.OP_K_69086DE265, is_start_node=True)
    def back_at_first(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_69086DE265)
    @operation_node(Lng.OP_K_C15B667179)
    def goto_salvage(self) -> OperationRoundResult:
        return self.round_by_goto_screen(screen_name='仓库-驱动仓库-驱动盘拆解')

    @node_from(from_name=Lng.OP_K_C15B667179)
    @operation_node(Lng.OP_K_1B054B196F)
    def click_filter(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '仓库-驱动仓库-驱动盘拆解', '按钮-快速选择',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_1B054B196F)
    @operation_node(Lng.OP_K_8DFBF031D6)
    def choose_level(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(
            self.last_screenshot, '仓库-驱动仓库-驱动盘拆解', f'按钮-{self.config.dismantle_level}',
            success_wait=1, retry_wait=1
        )

    @node_from(from_name=Lng.OP_K_8DFBF031D6)
    @operation_node(Lng.OP_K_3B7DA24E8A)
    def choose_abandon(self) -> OperationRoundResult:
        if self.config.dismantle_abandon:
            return self.round_by_find_and_click_area(self.last_screenshot, '仓库-驱动仓库-驱动盘拆解', '按钮-全选已弃置',
                                                     success_wait=1, retry_wait=1)
        else:
            return self.round_success('无需选择')

    @node_from(from_name=Lng.OP_K_8DFBF031D6, success=False)
    @node_from(from_name=Lng.OP_K_3B7DA24E8A)
    @node_from(from_name=Lng.OP_K_3B7DA24E8A, success=False)
    @operation_node(Lng.OP_K_5002EE3571)
    def click_filter_confirm(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '仓库-驱动仓库-驱动盘拆解', '按钮-快速选择-确认',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_5002EE3571)
    @node_notify(when=NotifyTiming.CURRENT_SUCCESS)
    @operation_node(Lng.OP_K_9D98742FE6)
    def click_salvage(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '仓库-驱动仓库-驱动盘拆解', '按钮-拆解',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_9D98742FE6)
    @operation_node(Lng.OP_K_7E89017F51)
    def click_salvage_confirm(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, '仓库-驱动仓库-驱动盘拆解', '按钮-拆解-确认',
                                                 success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_7E89017F51)
    @node_from(from_name=Lng.OP_K_7E89017F51, success=False)  # See code.
    @operation_node(Lng.OP_K_728FF4FC2F)
    def back_at_last(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())


def __debug():
    ctx = ZContext()
    ctx.init()
    app = DriveDiscDismantleApp(ctx)
    app.execute()


if __name__ == '__main__':
    __debug()

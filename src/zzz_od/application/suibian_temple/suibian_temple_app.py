from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import node_notify, NotifyTiming
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from zzz_od.application.suibian_temple import suibian_temple_const
from zzz_od.application.suibian_temple.operations.suibian_temple_adventure_squad import (
    SuibianTempleAdventureSquad,
)
from zzz_od.application.suibian_temple.operations.suibian_temple_auto_manage import SuibianTempleAutoManage
from zzz_od.application.suibian_temple.operations.suibian_temple_boo_box import (
    SuibianTempleBooBox,
)
from zzz_od.application.suibian_temple.operations.suibian_temple_craft import (
    SuibianTempleCraft,
)
from zzz_od.application.suibian_temple.operations.suibian_temple_good_goods import (
    SuibianTempleGoodGoods,
)
from zzz_od.application.suibian_temple.operations.suibian_temple_sales_stall import (
    SuibianTempleSalesStall,
)
from zzz_od.application.suibian_temple.operations.suibian_temple_yum_cha_sin import (
    SuibianTempleYumChaSin,
)
from zzz_od.application.suibian_temple.suibian_temple_config import SuibianTempleConfig
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.transport import Transport
from one_dragon.i18n import Lng


class SuibianTempleApp(ZApplication):

    """随便观:澄辉坪经营玩法自动化(游历/制造/售卖/派驻等)。消耗玩法自有资源(开物秘卷/云纹徽/丁尼等)。"""

    def __init__(self, ctx: ZContext):
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=suibian_temple_const.APP_ID,
            op_name=suibian_temple_const.APP_NAME,
        )
        self.config: SuibianTempleConfig = self.ctx.run_context.get_config(
            app_id=suibian_temple_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

    @operation_node(Lng.OP_K_9AC16F1573, is_start_node=True)
    def check_initial_screen(self) -> OperationRoundResult:
        # See code.
        screen_name, _ = self.check_screen_with_can_go(self.last_screenshot, '随便观-入口')

        if screen_name == '随便观-入口':
            return self.round_success(status=Lng.STATUS_K_5900862798)

        return self.round_success('不在随便观')

    @node_from(from_name=Lng.OP_K_9AC16F1573, status=Lng.STATUS_K_EAAEC21A66)
    @operation_node(Lng.OP_TELEPORT)
    def goto_category(self) -> OperationRoundResult:
        op = Transport(self.ctx, '澄辉坪', '随便观', wait_at_last=False)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_TELEPORT)
    @operation_node(Lng.OP_K_3ACF98E63F, timeout_seconds=60, node_max_retry_times=999)
    def goto_suibian_temple(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '前往随便观',
            '确认',
            '领取收益',
        ]
        result = self.round_by_ocr_and_click_by_priority(target_cn_list, ignore_cn_list=[])
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)

        # See code.
        current_screen_name = self.check_and_update_current_screen(
            self.last_screenshot, screen_name_list=['随便观-入口']
        )
        if current_screen_name is not None:
            return self.round_success(status=current_screen_name)

        # ->  ->
        if self.config.auto_manage_enabled:
            # ""  ""
            result = self.round_by_ocr(self.last_screenshot, target_cn='开始托管', lcs_percent=0.75)
            if result.is_success:
                return self.round_success(status=result.status)

        result = self.round_by_find_and_click_area(self.last_screenshot, '菜单', '返回')
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)

        return self.round_retry(status=Lng.STATUS_K_5D77797D30, wait=1)

    @node_from(from_name=Lng.OP_K_9AC16F1573, status=Lng.STATUS_K_5900862798)
    @node_from(from_name=Lng.OP_K_3ACF98E63F)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_3BEE16A481)
    def handle_auto_manage(self) -> OperationRoundResult:
        if self.config.auto_manage_enabled:
            op = SuibianTempleAutoManage(self.ctx)
            return self.round_by_op_result(op.execute())
        else:
            return self.round_success(status=Lng.STATUS_K_50ED297C4F)

    @node_from(from_name=Lng.OP_K_3BEE16A481, status=Lng.STATUS_K_50ED297C4F)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_9F78760E80)
    def handle_adventure_squad(self) -> OperationRoundResult:
        op = SuibianTempleAdventureSquad(
            self.ctx,
            claim=True,
            dispatch=not self.config.yum_cha_sin,  # See code.
        )
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_9F78760E80)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_5A56E74805)
    def handle_yum_cha_sin_submit(self) -> OperationRoundResult:
        if self.config.yum_cha_sin:
            op = SuibianTempleYumChaSin(self.ctx)
            return self.round_by_op_result(op.execute())
        else:
            return self.round_success(status=Lng.STATUS_K_EA4A363D8F)

    @node_from(from_name=Lng.OP_K_5A56E74805)  # See code.
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_20086C5DA7)
    def handle_adventure_squad_2(self) -> OperationRoundResult:
        op = SuibianTempleAdventureSquad(self.ctx, claim=False, dispatch=True)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_5A56E74805, status=Lng.STATUS_K_EA4A363D8F)
    @node_from(from_name=Lng.OP_K_20086C5DA7)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_DD5AAD23CA)
    def handle_craft(self) -> OperationRoundResult:
        op = SuibianTempleCraft(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_DD5AAD23CA)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_84FEEBF53C)
    def handle_sales_stall(self) -> OperationRoundResult:
        op = SuibianTempleSalesStall(self.ctx)
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_84FEEBF53C)
    @node_from(from_name=Lng.OP_K_3BEE16A481)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_2FEA5B29A3)
    def handle_good_goods(self) -> OperationRoundResult:
        if self.config.good_goods_purchase_enabled:
            op = SuibianTempleGoodGoods(self.ctx)
            return self.round_by_op_result(op.execute())
        else:
            return self.round_success(status=Lng.STATUS_K_EA4A363D8F)

    @node_from(from_name=Lng.OP_K_2FEA5B29A3)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_367870ED5F)
    def handle_boo_box(self) -> OperationRoundResult:
        """Check if Boo Nest purchase feature is enabled, determine next steps"""
        if self.config.boo_box_purchase_enabled:
            op = SuibianTempleBooBox(self.ctx)
            return self.round_by_op_result(op.execute())
        else:
            return self.round_success(status=Lng.STATUS_K_EA4A363D8F)

    @node_from(from_name=Lng.OP_K_367870ED5F)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_34BC183EA7)
    def handle_pawnshop(self) -> OperationRoundResult:
        return self.round_success(status=Lng.STATUS_K_EA4A363D8F)

    @node_from(from_name=Lng.OP_K_34BC183EA7)
    @operation_node(Lng.OP_K_728FF4FC2F)
    def back_at_last(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())


def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.run_context.start_running()
    ctx.run_context.current_instance_idx = ctx.current_instance_idx
    ctx.run_context.current_app_id = 'suibian_temple'
    ctx.run_context.current_group_id = 'one_dragon'
    app = SuibianTempleApp(ctx)
    app.execute()


if __name__ == '__main__':
    __debug()

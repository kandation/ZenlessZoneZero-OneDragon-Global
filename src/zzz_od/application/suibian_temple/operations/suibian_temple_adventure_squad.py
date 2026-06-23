from one_dragon.base.geometry.point import Point
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from zzz_od.application.suibian_temple.operations.suibian_temple_adventure_dispatch import (
    SuibianTempleAdventureDispatch,
    SuibianTempleAdventureDispatchDuration,
)
from zzz_od.application.suibian_temple.suibian_temple_config import (
    SuibianTempleAdventureMission,
    SuibianTempleConfig,
)
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class SuibianTempleAdventureSquad(ZOperation):

    def __init__(
        self,
        ctx: ZContext,
        claim: bool = True,
        dispatch: bool = True,
    ):
        """
        Suibian Temple - Adventure

        Must be called from Suibian Temple main interface, returns to Suibian Temple main interface after completion

        Steps
        0. Go to adventure screen
        1. If harvesting, click adventure squad; otherwise skip to 4
        2. Click adventure complete if any
            2.1. Click harvestable -> confirm
            2.2. Click auto select bangboo
            2.3. Low bangboo energy -> return to step 1
            2.4. Yinchaxian enabled and current objective is not dispatch -> return to step 1
            2.5. Dispatch -> return to step 1
        3. No more adventures complete, return to adventure main screen
        4. If dispatching, go to 5; otherwise go to 6
        5. Click dispatchable squad if any
            5.1. Execute dispatch op
        6. Return to Suibian Temple
        Args:
            ctx: context
        """
        ZOperation.__init__(
            self, ctx, op_name=f"{gt(Lng.GAME_K_4FF67D888A, 'game')} {gt(Lng.GAME_K_292BCA4D66, 'game')}"
        )

        self.claim: bool = claim  # See code.
        self.dispatch: bool = dispatch  # See code.
        self.config: SuibianTempleConfig = self.ctx.run_context.get_config(
            app_id='suibian_temple',
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        self.mission_list: list[type[SuibianTempleAdventureMission]] = [
            'fake',
            SuibianTempleAdventureMission[self.config.adventure_mission_1],
            SuibianTempleAdventureMission[self.config.adventure_mission_2],
            SuibianTempleAdventureMission[self.config.adventure_mission_3],
            SuibianTempleAdventureMission[self.config.adventure_mission_4],
        ]
        self.current_mission_idx: int = 0  # See code.

    @operation_node(Lng.OP_K_2C3AC42E5D, is_start_node=True)
    def goto_adventure(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(
            self.last_screenshot, '随便观-入口', '按钮-游历',
            success_wait=1, retry_wait=1,
            until_not_find_all=[('随便观-入口', '按钮-游历')]
        )

    @node_from(from_name=Lng.OP_K_2C3AC42E5D)
    @node_from(from_name=Lng.OP_K_5BD1C4B0F4)
    @node_from(from_name=Lng.OP_K_5BD1C4B0F4, success=False)
    @operation_node(Lng.OP_K_B9D8F7D238)
    def click_squad_team(self) -> OperationRoundResult:
        if not self.claim:
            return self.round_success(status=Lng.STATUS_K_EAF302160D)

        target_cn_list: list[str] = [
            '游历小队',
        ]
        return self.round_by_ocr_and_click_by_priority(target_cn_list, success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_B9D8F7D238, status=Lng.STATUS_K_DD1591E63D)
    @operation_node(Lng.OP_K_C13CE8F11A)
    def click_finish(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '游历完成',
            '游历小队',
        ]
        return self.round_by_ocr_and_click_by_priority(target_cn_list, success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_C13CE8F11A, status=Lng.STATUS_K_0E5F8722F0)
    @operation_node(Lng.OP_K_86EB468FA7)
    def click_claim(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '可收获',
        ]
        return self.round_by_ocr_and_click_by_priority(target_cn_list, success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_86EB468FA7, status=Lng.STATUS_K_B3A70578F0)
    @operation_node(Lng.OP_K_6ED49836C2)
    def click_confirm(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '确认',
        ]
        return self.round_by_ocr_and_click_by_priority(target_cn_list, success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_6ED49836C2, status=Lng.OP_CONFIRM)
    @operation_node(Lng.OP_K_5BD1C4B0F4)
    def execute_dispatch_1(self) -> OperationRoundResult:
        if not self.dispatch:
            return self.round_success(status=Lng.STATUS_K_98B18F0BC0)
        op = SuibianTempleAdventureDispatch(
            self.ctx,
            SuibianTempleAdventureDispatchDuration[self.config.adventure_duration],  # type: ignore
        )
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_B9D8F7D238, status=Lng.STATUS_K_EAF302160D)
    @node_from(from_name=Lng.OP_K_C13CE8F11A, success=False)
    @node_from(from_name=Lng.OP_K_C13CE8F11A, status=Lng.STATUS_K_DD1591E63D)
    @node_from(from_name=Lng.OP_K_F306209A0A, status=Lng.OP_K_E5E24DD167)
    @operation_node(Lng.OP_K_2BCC0029E5)
    def prepare_to_choose_mission(self) -> OperationRoundResult:
        if not self.dispatch:
            return self.round_success(status=Lng.STATUS_K_98B18F0BC0)

        self.current_mission_idx += 1
        if self.current_mission_idx >= len(self.mission_list):
            return self.round_success(status=Lng.STATUS_K_A6A6D348C8)

        return self.round_success()

    @node_from(from_name=Lng.OP_K_2BCC0029E5)
    @operation_node(Lng.OP_K_98C426B4C2)
    def choose_mission(self) -> OperationRoundResult:
        target_word_list = []
        ignore_word_list = []
        target_word_list.append(self.mission_list[self.current_mission_idx][:-2])
        for i in SuibianTempleAdventureMission:
            if i == self.mission_list[self.current_mission_idx]:
                continue
            if i[:-2] in target_word_list:
                continue
            target_word_list.append(i[:-2])
            ignore_word_list.append(i[:-2])

        result = self.round_by_ocr_and_click_by_priority(
            target_cn_list=target_word_list,
            ignore_cn_list=ignore_word_list,
            offset=Point(0, -100),
        )
        if result.is_success:
            return self.round_success(status=result.status, wait=1)

        start_point = self.ctx.controller.center_point
        if self.node_retry_times % 2 == 0:
            end_point = start_point + Point(-800, 0)
        else:
            end_point = start_point + Point(800, 0)
        self.ctx.controller.drag_to(start=start_point, end=end_point)

        return self.round_retry(status=Lng.STATUS_K_0FFF4982F4, wait=1)

    @node_from(from_name=Lng.OP_K_98C426B4C2)
    @operation_node(Lng.OP_K_7031F38F1C)
    def choose_sub_mission(self) -> OperationRoundResult:
        idx = self.mission_list[self.current_mission_idx][-1:]
        return self.round_by_click_area(
            '随便观-游历',
            f'标题-子副本-{idx}',
            success_wait=1,
            retry_wait=1,
        )

    @node_from(from_name=Lng.OP_K_7031F38F1C)
    @operation_node(Lng.OP_K_F306209A0A)
    def execute_dispatch_2(self) -> OperationRoundResult:
        op = SuibianTempleAdventureDispatch(
            self.ctx,
            SuibianTempleAdventureDispatchDuration[self.config.adventure_duration],  # type: ignore
        )
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_F306209A0A)  # See code.
    @node_from(from_name=Lng.OP_K_2BCC0029E5, status=Lng.STATUS_K_98B18F0BC0)
    @node_from(from_name=Lng.OP_K_2BCC0029E5, status=Lng.STATUS_K_A6A6D348C8)
    @node_from(from_name=Lng.OP_K_2BCC0029E5, success=False)
    @operation_node(Lng.OP_K_A4C6E4E021)
    def back_to_entry(self) -> OperationRoundResult:
        current_screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-入口'])
        if current_screen_name is not None:
            return self.round_success()

        result = self.round_by_find_and_click_area(self.last_screenshot, '菜单', '返回')
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)
        else:
            return self.round_retry(status=result.status, wait=1)


def __debug():
    ctx = ZContext()
    ctx.init_by_config()
    ctx.init_ocr()
    ctx.run_context.start_running()
    ctx.run_context.current_instance_idx = ctx.current_instance_idx
    ctx.run_context.current_app_id = 'suibian_temple'
    ctx.run_context.current_group_id = 'one_dragon'
    op = SuibianTempleAdventureSquad(ctx)
    op.execute()


if __name__ == '__main__':
    __debug()

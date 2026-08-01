from typing import ClassVar, List, Optional

from one_dragon.base.geometry.point import Point
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import NotifyTiming, node_notify
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from zzz_od.application.shiyu_defense import (
    shiyu_defense_const,
    shiyu_defense_team_utils,
)
from zzz_od.application.shiyu_defense.shiyu_defense_battle import ShiyuDefenseBattle
from zzz_od.application.shiyu_defense.shiyu_defense_config import (
    MultiRoomNodeConfig,
    ShiyuDefenseConfig,
    get_multi_room_config,
)
from zzz_od.application.shiyu_defense.shiyu_defense_run_record import (
    ShiyuDefenseRunRecord,
)
from zzz_od.application.shiyu_defense.shiyu_defense_team_utils import (
    DefensePhaseTeamInfo,
)
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from zzz_od.operation.choose_predefined_team import ChoosePredefinedTeam
from zzz_od.operation.compendium.tp_by_compendium import TransportByCompendium
from zzz_od.operation.deploy import Deploy
from one_dragon.i18n import Lng

# See code.
ROOM_NAMES = ['第一间', '第二间', '第三间']


class ShiyuDefenseApp(ZApplication):

    STATUS_ALL_FINISHED: ClassVar[str] = '所有节点都完成挑战'
    STATUS_NEXT_NODE: ClassVar[str] = '下一节点'
    STATUS_ROOM_COMPLETE: ClassVar[str] = '房间挑战完成'
    STATUS_ALL_ROOMS_COMPLETE: ClassVar[str] = '所有房间完成'

    def __init__(self, ctx: ZContext):
        ZApplication.__init__(
            self,
            ctx=ctx, app_id=shiyu_defense_const.APP_ID,
            op_name=shiyu_defense_const.APP_NAME,
        )

        self.config: ShiyuDefenseConfig = self.ctx.run_context.get_config(
            app_id=shiyu_defense_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        self.run_record: ShiyuDefenseRunRecord = self.ctx.run_context.get_run_record(
            instance_idx=self.ctx.current_instance_idx,
            app_id=shiyu_defense_const.APP_ID,
        )

        self.current_node_idx: int = 0  # 1
        self.phase_team_list: List[DefensePhaseTeamInfo] = []  # See code.
        self.phase_idx: int = 0  # See code.

        # See code.
        self.multi_room_config: Optional[MultiRoomNodeConfig] = None
        self.current_room_idx: int = 0
        self.room_teams: List[DefensePhaseTeamInfo] = []

    @operation_node(Lng.OP_TELEPORT, is_start_node=True)
    def tp(self) -> OperationRoundResult:
        op = TransportByCompendium(self.ctx, '作战', '式舆防卫战', '剧变节点')
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_TELEPORT)
    @operation_node(Lng.OP_K_0907F145B7, node_max_retry_times=60)
    def wait_loading(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '式舆防卫战', '前次行动最佳记录')
        if result.is_success:
            self.round_by_click_area('式舆防卫战', '前次-关闭')
            return self.round_wait(result.status, wait=2)

        # (“”)
        return self.round_by_find_area(self.last_screenshot, '式舆防卫战', '前哨档案', retry_wait=1)

    @node_from(from_name=Lng.OP_K_0907F145B7)
    @operation_node(Lng.OP_K_7E2B40FC86)
    def choose_node_idx(self) -> OperationRoundResult:
        idx = self.run_record.next_node_idx()

        if idx is None:
            return self.round_success(ShiyuDefenseApp.STATUS_ALL_FINISHED)

        self.current_node_idx = idx

        self.multi_room_config = get_multi_room_config(idx)

        # See code.
        if self.multi_room_config is not None:
            self.current_room_idx = 0
            self.room_teams = []
            result1 = self.round_by_find_and_click_area(
                self.last_screenshot,
                self.multi_room_config.screen_template,
                self.multi_room_config.node_area
            )
        else:
            result1 = self.round_by_find_and_click_area(self.last_screenshot, '式舆防卫战', ('节点-%02d' % idx))

        if result1.is_success:
            return self.round_wait(result1.status, wait=1)

        # See code.
        result = self.round_by_find_area(self.last_screenshot, '式舆防卫战', '下一步')
        if result.is_success:
            log.info(*log_nt('Current node %(p0)d', p0=self.current_node_idx))
            return self.round_success(result.status, wait=1)

        # See code.
        idx_to_check = (
            [i for i in range(idx, self.config.critical_max_node_idx + 1)]  # See code.
            + [i for i in range(1, idx)]
        )
        for i in idx_to_check:
            result2 = self.round_by_find_area(self.last_screenshot, '式舆防卫战', ('节点-%02d' % i))
            if not result2.is_success:
                continue

            if i > idx:
                for j in range(1, i):
                    self.run_record.add_node_finished(j)
            return self.round_wait(result2.status, wait=1)

        # ，（5/5）
        result3 = self.round_by_find_area(self.last_screenshot, '式舆防卫战', '剧变节点5/5')
        if result3.is_success:
            log.info(*log_nt('Detected that the defense battle is completed'))
            return self.round_success(ShiyuDefenseApp.STATUS_ALL_FINISHED)

        area = self.ctx.screen_loader.get_area('式舆防卫战', '节点区域')
        start_point = area.rect.center
        end_point = start_point + Point(-300, 0)
        self.ctx.controller.drag_to(start=start_point, end=end_point)

        return self.round_retry(result1.status, wait=1)

    @node_from(from_name=Lng.OP_K_7E2B40FC86)
    @node_from(from_name=Lng.OP_K_69415238BB)
    @operation_node(Lng.OP_K_009E3180C0, node_max_retry_times=10)
    def check_weakness(self) -> OperationRoundResult:
        if self.multi_room_config is not None:
            # See code.
            self.room_teams = shiyu_defense_team_utils.calc_teams_for_multi_room(
                self.ctx, self.last_screenshot, self.multi_room_config
            )
            for idx, team in enumerate(self.room_teams):
                predefined_team = self.ctx.team_config.get_team_by_idx(team.team_idx)
                log.info(*log_nt('%(p0)s Weakness:%(p1)s Resistance:%(p2)s Team:%(p3)s', p0=ROOM_NAMES[idx], p1=[i.value for i in team.phase_weakness], p2=[i.value for i in team.phase_resistance], p3=predefined_team.name if predefined_team else '无'))

            if len(self.room_teams) < self.multi_room_config.room_count:
                return self.round_retry('配队计算失败 请检查配置', wait=1)
            for idx, team in enumerate(self.room_teams):
                if team.team_idx < 0:
                    return self.round_retry(f'{ROOM_NAMES[idx]}未找到编队', wait=1)
            return self.round_success('多间模式')

        # See code.
        self.phase_team_list = shiyu_defense_team_utils.calc_teams(self.ctx, self.last_screenshot)

        for idx, team in enumerate(self.phase_team_list):
            predefined_team = self.ctx.team_config.get_team_by_idx(team.team_idx)
            log.info(*log_nt('Stage %(p0)d', p0=idx))
            log.info(*log_nt('Weakness: %(p0)s', p0=[i.value for i in team.phase_weakness]))
            log.info(*log_nt('Resistance: %(p0)s', p0=[i.value for i in team.phase_resistance]))
            log.info(*log_nt('Team composition: %(p0)s', p0=predefined_team.name))
            log.info(*log_nt('Auto combat: %(p0)s', p0=predefined_team.auto_battle))

        if len(self.phase_team_list) < 2:
            return self.round_retry('当前配置计算配队未足够多阶段 请检查配置', wait=1)

        return self.round_by_click_area('式舆防卫战', '角色头像',
                                        success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_009E3180C0)
    @operation_node(Lng.OP_K_C5C50DDB12)
    def choose_team(self) -> OperationRoundResult:
        target_team_idx_list = [i.team_idx for i in self.phase_team_list]
        op = ChoosePredefinedTeam(self.ctx, target_team_idx_list)
        return self.round_by_op_result(op.execute())

    # ====================  ====================

    @node_from(from_name=Lng.OP_K_009E3180C0, status=Lng.STATUS_K_0596E2AD4D)
    @node_from(from_name=Lng.OP_K_9309434BBE, status=STATUS_ROOM_COMPLETE)
    @operation_node(Lng.OP_K_B8190FCA0D)
    def multi_room_select(self) -> OperationRoundResult:
        log.info(*log_nt('Select room: %(p0)s', p0=ROOM_NAMES[self.current_room_idx]))
        return self.round_by_click_area(self.multi_room_config.screen_template, ROOM_NAMES[self.current_room_idx], success_wait=1)

    @node_from(from_name=Lng.OP_K_B8190FCA0D)
    @operation_node(Lng.OP_K_5C783B0BD3, node_max_retry_times=10)
    def multi_room_prepare(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, self.multi_room_config.screen_template, '出战')
        if result.is_success:
            return self.round_success(result.status)

        result = self.round_by_find_and_click_area(self.last_screenshot, self.multi_room_config.screen_template, '预备编队', success_wait=1)
        if result.is_success:
            op = ChoosePredefinedTeam(self.ctx, [self.room_teams[self.current_room_idx].team_idx])
            op.execute()
            return self.round_by_find_and_click_area(self.last_screenshot, self.multi_room_config.screen_template, '预备出战', success_wait=1, retry_wait=1)

        return self.round_by_find_and_click_area(self.last_screenshot, '式舆防卫战', '下一步', success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_5C783B0BD3)
    @operation_node(Lng.OP_K_F55DB44D64, node_max_retry_times=10)
    def multi_room_deploy(self) -> OperationRoundResult:
        return self.round_by_find_and_click_area(self.last_screenshot, self.multi_room_config.screen_template, '出战', success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_F55DB44D64)
    @operation_node(Lng.OP_K_023CC04C86)
    def multi_room_battle(self) -> OperationRoundResult:
        op = ShiyuDefenseBattle(self.ctx, self.room_teams[self.current_room_idx].team_idx)
        return self.round_success() if op.execute().success else self.round_success('战斗失败')

    @node_from(from_name=Lng.OP_K_023CC04C86)
    @operation_node(Lng.OP_K_9309434BBE, node_max_retry_times=30)
    def multi_room_exit(self) -> OperationRoundResult:
        result = self.round_by_find_and_click_area(self.last_screenshot, '式舆防卫战', '战斗结束-退出', success_wait=2)
        if result.is_success:
            self.current_room_idx += 1
            if self.current_room_idx >= self.multi_room_config.room_count:
                self.run_record.add_node_finished(self.current_node_idx)
                return self.round_success(ShiyuDefenseApp.STATUS_ALL_ROOMS_COMPLETE)
            return self.round_success(ShiyuDefenseApp.STATUS_ROOM_COMPLETE)
        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_9309434BBE, status=STATUS_ALL_ROOMS_COMPLETE)
    @operation_node(Lng.OP_K_303365327E, node_max_retry_times=30)
    def multi_room_back(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '式舆防卫战', '前哨档案')
        if result.is_success:
            return self.round_success(result.status)
        return self.round_by_click_area('菜单', '返回', success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_023CC04C86, status=Lng.STATUS_K_2EE62EECCC)
    @operation_node(Lng.OP_K_D708601CD9, node_max_retry_times=30)
    def multi_room_failed(self) -> OperationRoundResult:
        result = self.round_by_find_area(self.last_screenshot, '式舆防卫战', '前哨档案')
        if result.is_success:
            return self.round_success(result.status)
        return self.round_by_click_area('菜单', '返回', success_wait=1, retry_wait=1)

    # ====================  ====================

    @node_from(from_name=Lng.OP_K_C5C50DDB12)
    @operation_node(Lng.OP_K_8CBF72FF61)
    def deploy(self) -> OperationRoundResult:
        op = Deploy(self.ctx)
        self.phase_idx = 0
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_8CBF72FF61)
    @operation_node(Lng.UI_AUTO_BATTLE)
    def shiyu_battle(self) -> OperationRoundResult:
        op = ShiyuDefenseBattle(self.ctx, self.phase_team_list[self.phase_idx].team_idx)

        op_result = op.execute()
        if op_result.success:
            self.phase_idx += 1
            if self.phase_idx >= len(self.phase_team_list):
                self.run_record.add_node_finished(self.current_node_idx)
                return self.round_success(ShiyuDefenseApp.STATUS_NEXT_NODE)
            else:
                return self.round_wait()
        else:
            return self.round_success()

    @node_from(from_name=Lng.UI_AUTO_BATTLE, status=STATUS_NEXT_NODE)
    @node_notify(when=NotifyTiming.PREVIOUS_DONE, detail=True)
    @operation_node(Lng.OP_K_69415238BB)
    def to_next_node(self) -> OperationRoundResult:
        # See code.
        result = self.round_by_find_area(self.last_screenshot, '式舆防卫战', '下一步')
        if result.is_success:
            self.current_node_idx += 1
            return self.round_success(result.status, wait=1)

        if self.current_node_idx == self.config.critical_max_node_idx:
            # See code.
            return self.round_by_find_and_click_area(self.last_screenshot, '式舆防卫战', '战斗结束-退出',
                                                     success_wait=5, retry_wait=1)
        else:
            result = self.round_by_find_and_click_area(self.last_screenshot, '式舆防卫战', '战斗结束-下一防线')
            if result.is_success:
                return self.round_wait(result.status, wait=1)

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_69415238BB, success=False)
    @node_from(from_name=Lng.OP_K_69415238BB, status=Lng.STATUS_K_7A1F815FE8)
    @operation_node(Lng.OP_K_AB9632473B, node_max_retry_times=60)
    def all_node_finished(self) -> OperationRoundResult:
        # “”
        result = self.round_by_find_area(self.last_screenshot, '式舆防卫战', '前哨档案')
        if result.is_success:
            return self.round_success(result.status, wait=1)

        result = self.round_by_find_and_click_area(self.last_screenshot, '式舆防卫战', '战斗结束-退出')
        if result.is_success:
            return self.round_wait(result.status, wait=5)
        else:
            return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_AB9632473B)
    @node_from(from_name=Lng.OP_K_7E2B40FC86, status=STATUS_ALL_FINISHED)
    @node_from(from_name=Lng.OP_K_303365327E)
    @node_notify(when=NotifyTiming.CURRENT_DONE, detail=True)
    @operation_node(Lng.OP_K_BAA6129CA7)
    def claim_reward(self) -> OperationRoundResult:
        # （）
        result = self.round_by_find_area(self.last_screenshot, '式舆防卫战', '领取奖励-界面')
        if result.is_success:
            # ，（）
            self.round_by_click_area('式舆防卫战', '全部领取')
            return self.round_success('全部领取', wait=1)

        # ，
        result = self.round_by_click_area('式舆防卫战', '奖励入口')
        if result.is_success:
            return self.round_wait(result.status, wait=0.5)

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.OP_K_BAA6129CA7)
    @operation_node(Lng.OP_K_BE7373ECB7)
    def close_reward(self) -> OperationRoundResult:
        # (“”)
        result = self.round_by_find_area(self.last_screenshot, '式舆防卫战', '前哨档案')
        if result.is_success:
            return self.round_success(result.status)

        result = self.round_by_find_and_click_area(self.last_screenshot, '式舆防卫战', '领取奖励-确认')
        if result.is_success:
            return self.round_wait(result.status, wait=0.5)

        result = self.round_by_click_area('式舆防卫战', '领取奖励-关闭')
        if result.is_success:
            return self.round_wait(result.status, wait=0.5)

        return self.round_retry(result.status, wait=1)

    @node_from(from_name=Lng.UI_AUTO_BATTLE)  # See code.
    @node_from(from_name=Lng.OP_K_BE7373ECB7)
    @node_from(from_name=Lng.OP_K_D708601CD9)
    @operation_node(Lng.OP_K_8F9C88A3F5)
    def back_after_all(self) -> OperationRoundResult:
        log.info(*log_nt("After new refresh, go to 'Shiyu Defense' to reset run records"))
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())


def __debug():
    ctx = ZContext()
    ctx.init_by_config()
    ctx.init_ocr()

    from one_dragon.utils import debug_utils
    screen = debug_utils.get_debug_image('_1728799789929')

    app = ShiyuDefenseApp(ctx)
    app.execute()


if __name__ == '__main__':
    __debug()

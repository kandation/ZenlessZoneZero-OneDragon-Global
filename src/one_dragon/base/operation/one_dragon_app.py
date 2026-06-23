from typing import ClassVar, List, Optional

from one_dragon.base.config.game_account_config import GameAccountConfig
from one_dragon.base.config.one_dragon_config import InstanceRun, OneDragonInstance
from one_dragon.base.controller.controller_base import ControllerBase
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.application.group_application import GroupApplication
from one_dragon.base.operation.application_base import Application
from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.base.operation.operation import Operation
from one_dragon.base.operation.operation_base import OperationResult
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng


class OneDragonApp(Application):

    STATUS_ALL_DONE: ClassVar[str] = Lng.STATUS_K_FE0CC2A89A
    STATUS_NEXT: ClassVar[str] = '下一个'
    STATUS_NO_LOGIN: ClassVar[str] = "下一个"

    def __init__(
        self,
        ctx: OneDragonContext,
        op_to_enter_game: Optional[Operation] = None,
        op_to_switch_account: Optional[Operation] = None,
    ):
        Application.__init__(
            self,
            ctx,
            app_id=application_const.ONE_DRAGON_APP_ID,
            op_name=application_const.ONE_DRAGON_APP_NAME,
            op_to_enter_game=op_to_enter_game,
        )

        self._instance_list: List[OneDragonInstance] = []  # See code.
        self._instance_idx: int = 0  # See code.
        self._instance_start_idx: int = 0  # See code.
        self._op_to_switch_account: Operation = op_to_switch_account  # op

        self._last_account_config: GameAccountConfig | None = None
        self._last_controller: ControllerBase | None = None

    def handle_init(self) -> None:
        """
        Initialization before execution, implemented by subclasses
        Note that initialization should be comprehensive for easy reuse of a command
        """
        current_instance = self.ctx.one_dragon_config.current_active_instance
        if self.ctx.one_dragon_config.instance_run == InstanceRun.ALL.value.value:
            self._instance_list = self.ctx.one_dragon_config.instance_list_in_od

            if not self._instance_list:
                if current_instance is not None:
                    self._instance_list = [current_instance]
                else:
                    raise RuntimeError('未找到可以在一条龙中运行的实例')

            self._instance_start_idx = 0
            if current_instance is not None:
                for idx, instance in enumerate(self._instance_list):
                    if instance.idx == current_instance.idx:
                        self._instance_start_idx = idx
                        break
        else:
            self._instance_list = [current_instance]
            self._instance_start_idx = 0

        self._instance_idx = self._instance_start_idx

        if current_instance not in self._instance_list:
            self.ctx.switch_instance(self._instance_list[self._instance_idx].idx)

    @node_from(from_name=Lng.OP_K_AFD5DCD4EB, status=STATUS_NEXT)  # See code.
    @operation_node(Lng.OP_K_D8E807F1ED, is_start_node=True)
    def run_group_app(self) -> OperationRoundResult:
        op = GroupApplication(
            ctx=self.ctx,
            group_id=application_const.DEFAULT_GROUP_ID,
            op_to_enter_game=self.op_to_enter_game
        )
        return self.round_by_op_result(op.execute())

    @node_from(from_name=Lng.OP_K_D8E807F1ED)
    @operation_node(Lng.OP_K_C794CE99DE, screenshot_before_round=False)
    def switch_instance(self) -> OperationRoundResult:
        self._last_account_config = self.ctx.game_account_config
        self._last_controller = self.ctx.controller

        self._instance_idx += 1
        if self._instance_idx >= len(self._instance_list):
            self._instance_idx = 0
        self.ctx.switch_instance(self._instance_list[self._instance_idx].idx)
        log.info(*log_nt('Next instance %(p0)s', p0=self.ctx.one_dragon_config.current_active_instance.name))

        if (self._last_account_config is not None
            and self._last_account_config.game_path != self.ctx.game_account_config.game_path
        ):
            return self.round_success(status=Lng.STATUS_K_9A807AC9F2)

        return self.round_success()

    @node_from(from_name=Lng.OP_K_C794CE99DE, status=Lng.STATUS_K_9A807AC9F2)
    @operation_node(Lng.UI_K_9EE12CA5DC, screenshot_before_round=False)
    def close_game(self) -> OperationRoundResult:
        # ,
        if self._last_controller is None:
            return self.round_success()

        if self._last_controller.is_game_window_ready:
            # See code.
            self._last_controller.close_game()
            return self.round_retry('检查是否关闭成功', wait=3)

        # , ,
        log.info(*log_nt('Waiting for game to release file lock (10s)...'))
        return self.round_success(wait=10)

    @node_from(from_name=Lng.OP_K_C794CE99DE)
    @operation_node(Lng.OP_SWITCH_ACCOUNT, screenshot_before_round=False)
    def switch_account(self) -> OperationRoundResult:
        if len(self._instance_list) == 1:
            return self.round_success('No account switch needed')
        if self._op_to_switch_account is None:
            return self.round_fail('未实现切换账号')
        else:
            # return self.round_success(wait=1)  #
            return self.round_by_op_result(self._op_to_switch_account.execute())

    @node_from(from_name=Lng.UI_K_9EE12CA5DC)
    @operation_node(Lng.OP_K_957F1BB254, screenshot_before_round=False)
    def after_close_game(self) -> OperationRoundResult:
        if self.op_to_enter_game is None:
            return self.round_fail('未提供打开游戏方式')
        else:
            return self.round_by_op_result(self.op_to_enter_game.execute())

    @node_from(from_name=Lng.OP_SWITCH_ACCOUNT)
    @node_from(from_name=Lng.OP_K_957F1BB254)
    @operation_node(Lng.OP_K_AFD5DCD4EB, screenshot_before_round=False)
    def after_switch_account(self) -> OperationRoundResult:
        if self._instance_idx == self._instance_start_idx:  # See code.
            return self.round_success(OneDragonApp.STATUS_ALL_DONE)
        else:
            return self.round_success(OneDragonApp.STATUS_NEXT)

    def after_operation_done(self, result: OperationResult):
        Application.after_operation_done(self, result)

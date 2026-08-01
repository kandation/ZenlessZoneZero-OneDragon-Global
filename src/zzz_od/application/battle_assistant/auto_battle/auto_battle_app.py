from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from one_dragon.base.controller.pc_button import pc_button_utils
from one_dragon.base.operation.operation_base import OperationResult
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from zzz_od.application.battle_assistant.auto_battle import auto_battle_const
from zzz_od.application.zzz_application import ZApplication
from zzz_od.config.game_config import ControlMethodEnum
from one_dragon.i18n import Lng

if TYPE_CHECKING:
    from zzz_od.context.zzz_context import ZContext


class AutoBattleApp(ZApplication):

    """自动战斗:辅助工具,按配置循环播放战斗指令(搭配手动操作的战斗)。非玩法、无独立消耗。"""

    EVENT_OP_LOADED: ClassVar[str] = '指令已加载'

    def __init__(self, ctx: ZContext):
        """
        Dodge after recognition
        """
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=auto_battle_const.APP_ID,
            op_name=auto_battle_const.APP_NAME,
        )

    def handle_init(self) -> None:
        """
        Initialization before execution, implemented by subclasses
        Note that initialization should be comprehensive for easy reuse of a command
        """
        pass

    @operation_node(Lng.OP_K_32D63583BB, is_start_node=True)
    def check_gamepad(self) -> OperationRoundResult:
        """
        Detect gamepad
        :return:
        """
        gamepad_type = self.ctx.battle_assistant_config.control_method
        if gamepad_type == ControlMethodEnum.KEYBOARD.value.value:
            self.ctx.controller.enable_keyboard()

            return self.round_success(status=Lng.STATUS_K_8420739F62)
        elif not pc_button_utils.is_vgamepad_installed():
            self.ctx.controller.enable_keyboard()
            return self.round_fail(status=Lng.STATUS_K_29931D1379)
        elif self.ctx.battle_assistant_config.control_method == ControlMethodEnum.XBOX.value.value:
            self.ctx.controller.enable_xbox()
            self.ctx.controller.btn_controller.set_key_press_time(self.ctx.game_config.xbox_key_press_time)
        elif self.ctx.battle_assistant_config.control_method == ControlMethodEnum.DS4.value.value:
            self.ctx.controller.enable_ds4()
            self.ctx.controller.btn_controller.set_key_press_time(self.ctx.game_config.ds4_key_press_time)
        return self.round_success(status=Lng.STATUS_K_5CE8A3EACB)

    @node_from(from_name=Lng.OP_K_32D63583BB)
    @operation_node(Lng.OP_K_F7FF5E031D)
    def load_op(self) -> OperationRoundResult:
        """
        Load battle commands
        :return:
        """
        try:
            self.ctx.auto_battle_context.init_auto_op(
                sub_dir='auto_battle',
                op_name=self.ctx.battle_assistant_config.auto_battle_config,
            )
            self.ctx.auto_battle_context.auto_ultimate_enabled = self.ctx.battle_assistant_config.auto_ultimate_enabled
        except Exception:
            # ， Fail，
            return self.round_fail(status=Lng.STATUS_K_FE3223EF84)

        self.ctx.dispatch_event(
            AutoBattleApp.EVENT_OP_LOADED,
            self.ctx.auto_battle_context.auto_op,
        )
        self.ctx.auto_battle_context.start_auto_battle()
        # ，
        # start_auto_battle ， True
        self.ctx.auto_battle_context.auto_ultimate_enabled = self.ctx.battle_assistant_config.auto_ultimate_enabled

        return self.round_success()

    @node_from(from_name=Lng.OP_K_F7FF5E031D)
    @operation_node(Lng.OP_K_0508FF47CA, mute=True)
    def check_screen(self) -> OperationRoundResult:
        """
        Recognize current screen and perform clicks
        :return:
        """
        self.ctx.auto_battle_context.check_battle_state(self.last_screenshot, self.last_screenshot_time)
        return self.round_wait(wait_round_time=self.ctx.battle_assistant_config.screenshot_interval)

    def handle_pause(self, e=None):
        self.ctx.auto_battle_context.stop_auto_battle()

    def handle_resume(self, e=None):
        if self.current_node.node is not None and self.current_node.node.cn == '画面识别':
            self.ctx.auto_battle_context.resume_auto_battle()

    def after_operation_done(self, result: OperationResult) -> None:
        # try/finally 保证基类 after_operation_done 必跑(运行记录/通知/APPLICATION_STOP),
        # 即便 stop_auto_battle(多步收尾)抛异常也不跳过(CodeRabbit review)。
        try:
            self.ctx.auto_battle_context.stop_auto_battle()
        finally:
            ZApplication.after_operation_done(self, result)

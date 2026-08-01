from one_dragon.base.controller.pc_button import pc_button_utils
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from zzz_od.application.battle_assistant.auto_battle.auto_battle_app import (
    AutoBattleApp,
)
from zzz_od.application.battle_assistant.dodge_assitant import dodge_assistant_const
from zzz_od.application.zzz_application import ZApplication
from zzz_od.auto_battle import auto_battle_utils
from zzz_od.config.game_config import ControlMethodEnum
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng


class DodgeAssistantApp(ZApplication):

    """闪避助手:辅助工具,战斗中自动闪避。非玩法、无独立消耗。"""

    def __init__(self, ctx: ZContext):
        """
        Dodge after recognition
        """
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=dodge_assistant_const.APP_ID,
            op_name=dodge_assistant_const.APP_NAME,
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
        if self.ctx.battle_assistant_config.control_method == ControlMethodEnum.KEYBOARD.value.value:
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
                sub_dir='dodge',
                op_name=self.ctx.battle_assistant_config.dodge_assistant_config
            )
        except Exception as e:
            return self.round_fail(status=f'加载指令失败: {e}')

        self.ctx.dispatch_event(
            AutoBattleApp.EVENT_OP_LOADED,
            self.ctx.auto_battle_context.auto_op
        )
        self.ctx.auto_battle_context.start_auto_battle()

        return self.round_success()

    @node_from(from_name=Lng.OP_K_F7FF5E031D)
    @operation_node(Lng.OP_K_DDFB7D7E47, mute=True)
    def check_dodge(self) -> OperationRoundResult:
        """
        Recognize current screen and perform clicks
        :return:
        """
        self.ctx.auto_battle_context.check_battle_state(self.last_screenshot, self.last_screenshot_time)

        return self.round_wait(wait_round_time=self.ctx.battle_assistant_config.screenshot_interval)

    def handle_pause(self, e=None):
        self.ctx.auto_battle_context.stop_auto_battle()

    def handle_resume(self, e=None):
        if self.current_node.node is not None and self.current_node.node.cn == '闪避判断':
            self.ctx.auto_battle_context.resume_auto_battle()

from one_dragon.base.conditional_operation.atomic_op import AtomicOp
from one_dragon.base.conditional_operation.loader import ConditionalOperatorLoader
from one_dragon.base.conditional_operation.operation_def import OperationDef
from one_dragon.base.controller.pc_button import pc_button_utils
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from zzz_od.application.devtools.operation_debug import operation_debug_const
from zzz_od.application.devtools.operation_debug.operation_debug_config import (
    OperationDebugConfig,
)
from zzz_od.application.zzz_application import ZApplication
from zzz_od.auto_battle.auto_battle_operator import AutoBattleOperator
from zzz_od.config.game_config import ControlMethodEnum
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng


class OperationDebugApp(ZApplication):

    """指令调试:开发工具,加载并执行指令序列用于调试。非玩法。"""

    def __init__(self, ctx: ZContext):
        """
        Dodge after recognition
        """
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=operation_debug_const.APP_ID,
            op_name=operation_debug_const.APP_NAME,
        )

        self.ops: list[AtomicOp] | None = None
        self.op_idx: int = 0
        self.config: OperationDebugConfig | None = None

    def _get_config(self) -> OperationDebugConfig:
        if self.config is not None:
            return self.config
        self.config = self.ctx.run_context.get_config(
            app_id=operation_debug_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        return self.config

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
    @operation_node(Lng.OP_K_BD887C0B09)
    def load_op(self) -> OperationRoundResult:
        """
        Load battle commands
        :return:
        """
        template_name = self._get_config().operation_template

        try:
            # See code.
            template_data = ConditionalOperatorLoader.load_yaml_config(
                sub_dir=['auto_battle_operation'],
                template_name=template_name,
                read_from_merged=False
            )

            # AutoBattleOperator  atomic_op
            op = AutoBattleOperator(self.ctx.auto_battle_context, 'auto_battle', '全配队通用')

            # See code.
            operations = template_data.get('operations', [])
            if len(operations) == 0:
                return self.round_fail('操作模板中没有找到可执行的操作')

            # ConditionalOperatorLoader
            loader = ConditionalOperatorLoader(
                sub_dir=['auto_battle_operation'],
                template_name=template_name,
                operation_template_sub_dir=['auto_battle_operation'],
                state_handler_template_sub_dir=['auto_battle_state_handler'],
                read_from_merged=False
            )

            self.ops = []
            for operation_data in operations:
                operation_def = OperationDef(operation_data)
                # load_template_for_operation
                expanded_operations = loader.load_template_for_operation(
                    operation_def, set()
                )
                for expanded_op in expanded_operations:
                    self.ops.append(op.get_atomic_op(expanded_op))

            self.op_idx = 0
            return self.round_success()
        except Exception:
            log.error(*log_nt('Command template load failed'), exc_info=True)
            return self.round_fail()

    @node_from(from_name=Lng.OP_K_BD887C0B09)
    @operation_node(Lng.OP_K_00DFA22140)
    def run_operations(self) -> OperationRoundResult:
        """
        Execute instructions
        :return:
        """
        self.ops[self.op_idx].execute()
        self.op_idx += 1
        if self.op_idx >= len(self.ops):
            if self._get_config().repeat_enabled:
                self.op_idx = 0
                return self.round_wait()
            else:
                return self.round_success()
        else:
            return self.round_wait()

from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from typing import TYPE_CHECKING, Any

from one_dragon.base.conditional_operation.atomic_op import AtomicOp
from one_dragon.base.conditional_operation.loader import ConditionalOperatorLoader
from one_dragon.base.conditional_operation.operation_def import OperationDef
from one_dragon.base.conditional_operation.operator import ConditionalOperator
from one_dragon.utils import thread_utils
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from zzz_od.auto_battle.atomic_op.btn_lock import AtomicBtnLock
from zzz_od.auto_battle.atomic_op.turn import AtomicTurn
from zzz_od.context.zzz_context import ZContext

if TYPE_CHECKING:
    from zzz_od.auto_battle.auto_battle_context import AutoBattleContext

_auto_battle_operator_executor = ThreadPoolExecutor(thread_name_prefix='_auto_battle_operator_executor', max_workers=2)

# See code.
FALLBACK_TEMPLATE_NAME = '全配队通用'


class AutoBattleOperator(ConditionalOperator):

    def __init__(
        self,
        ctx: AutoBattleContext,
        sub_dir: str,
        template_name: str,
        read_from_merged: bool = True,
    ):
        original_file_path = ConditionalOperatorLoader.get_yaml_file_path(
            sub_dir=[sub_dir],
            template_name=template_name,
            read_from_merged=read_from_merged,
        )
        if not os.path.exists(original_file_path):
            log.warning(*log_pt('Auto combat config %(p0)s not found, fallback to %(p1)s', original_file_path, FALLBACK_TEMPLATE_NAME))
            template_name = FALLBACK_TEMPLATE_NAME

        ConditionalOperator.__init__(
            self,
            sub_dir=[sub_dir],
            template_name=template_name,
            operation_template_sub_dir=['auto_battle_operation'],
            state_handler_template_sub_dir=['auto_battle_state_handler'],
            read_from_merged=read_from_merged,
            state_record_service=ctx.state_record_service,
        )

        # zzz
        self.author: str = ''  # See code.
        self.homepage: str = ''
        self.thanks: str = ''
        self.version: str = ''
        self.introduction: str = ''
        self.team_list: list[list[str]] = []  # See code.

        self.check_dodge_interval: float = 0.02  # See code.
        self.check_agent_interval: float = 0.5  # See code.
        self.check_chain_interval: float = 1  # See code.
        self.check_quick_interval: float = 0.5  # See code.
        self.check_end_interval: float = 5  # See code.
        self.target_lock_interval: float = 1  # See code.
        self.abnormal_status_interval: float = 0  # See code.
        self.auto_lock_interval = 1  # See code.
        self.auto_turn_interval = 2  # See code.

        self.ctx: AutoBattleContext = ctx

        # See code.
        self.last_lock_time: float = 0  # See code.
        self.last_turn_time: float = 0  # See code.

        # See code.
        self._stop_event = Event()
        self._periodic_generation: int = 0  # See code.

    def load_other_info(self, data: dict[str, Any]) -> None:
        """
        Args:
            data:
        """
        self.author = data.get('author', '')
        self.homepage = data.get('homepage', 'https://qm.qq.com/q/wuVRYuZzkA')
        self.thanks = data.get('thanks', '')
        self.version = data.get('version', '')
        self.introduction = data.get('introduction', '')
        self.team_list = data.get('team_list', [])

        self.check_dodge_interval = data.get('check_dodge_interval', 0.02)
        self.check_agent_interval = data.get('check_agent_interval', 0.5)
        self.check_chain_interval = data.get('check_chain_interval', 1)
        self.check_quick_interval = data.get('check_quick_interval', 0.5)
        self.check_end_interval = data.get('check_end_interval', 5)
        self.target_lock_interval = data.get('target_lock_interval', 1)
        self.abnormal_status_interval = data.get('abnormal_status_interval', 0)
        self.auto_lock_interval = data.get('auto_lock_interval', 1)
        self.auto_turn_interval = data.get('auto_turn_interval', 2)

    def init_before_running(self) -> tuple[bool, str]:
        """
        Initialize before running
        :return:
        """
        try:
            ConditionalOperator.init(self)
            log.info(*log_pt('Auto combat config loaded: %(p0)s', self.get_template_name()))
            return True, ''
        except Exception:
            log.error(*log_nt('Auto combat init failed; if shared formation, notify author'), exc_info=True)
            return False, '初始化失败'

    def get_atomic_op(self, op_def: OperationDef) -> AtomicOp:
        """
        Args:
            op_def: 

        Returns:
            AtomicOp:
        """
        return self.ctx.atomic_op_factory.get_atomic_op(op_def)

    def dispose(self) -> None:
        """
        Dispose. Note: unbind all event listeners.
        :return:
        """
        ConditionalOperator.dispose(self)

    def start_running_async(self) -> bool:
        success = ConditionalOperator.start_running_async(self)
        if success:
            self._periodic_generation += 1
            self._stop_event.clear()
            gen = self._periodic_generation
            lock_f = _auto_battle_operator_executor.submit(self.operate_periodically, gen)
            lock_f.add_done_callback(thread_utils.handle_future_result)

        return success

    def operate_periodically(self, generation: int) -> None:
        """
        Periodically perform actions

        1. Lock onto enemy
        2. Turn - chance to find enemies too far behind; in Lost Land, can rotate lower entrance
        :return:
        """
        if self.auto_lock_interval <= 0 and self.auto_turn_interval <= 0:  # See code.
            return
        lock_op = AtomicBtnLock(self.ctx)
        turn_op = AtomicTurn(self.ctx, 100)
        while self.is_running and self._periodic_generation == generation:
            now = time.time()

            if not self.ctx.last_check_in_battle:  # See code.
                if self._stop_event.wait(timeout=0.2):
                    break
                continue

            any_done: bool = False
            if not self.is_running:
                break
            if self.auto_lock_interval > 0 and now - self.last_lock_time > self.auto_lock_interval:
                lock_op.execute()
                self.last_lock_time = now
                any_done = True
            if not self.is_running:
                break
            if self.auto_turn_interval > 0 and now - self.last_turn_time > self.auto_turn_interval:
                turn_op.execute()
                self.last_turn_time = now
                any_done = True

            if not any_done:
                if self._stop_event.wait(timeout=0.2):
                    break

    def stop_running(self) -> None:
        """
        Stop execution
        """
        self._stop_event.set()
        ConditionalOperator.stop_running(self)

    @staticmethod
    def after_app_shutdown() -> None:
        """
        Cleanup after the entire script finishes running
        """
        _auto_battle_operator_executor.shutdown(wait=False, cancel_futures=True)


def __debug():
    ctx = ZContext()
    ctx.init()
    auto_op = AutoBattleOperator(ctx.auto_battle_context, 'auto_battle', '全配队通用')
    auto_op.init()
    auto_op.usage_states
    # auto_op.start_running_async()
    # time.sleep(5)
    # auto_op.stop_running()


if __name__ == '__main__':
    __debug()

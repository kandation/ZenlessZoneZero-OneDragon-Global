from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor, Future
from typing import List, Any, Tuple, Dict, TYPE_CHECKING

from cv2.typing import MatLike

from one_dragon.base.conditional_operation.state_recorder import StateRecord
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from zzz_od.auto_battle.target_state.target_state_checker import TargetStateChecker
from zzz_od.context.zzz_context import ZContext
from zzz_od.game_data.target_state import DETECTION_TASKS, DetectionTask

if TYPE_CHECKING:
    from zzz_od.auto_battle.auto_battle_operator import AutoBattleOperator


# ，
_target_context_executor = ThreadPoolExecutor(thread_name_prefix='od_target_context', max_workers=8)


class AutoBattleTargetContext:
    """
    A data-driven, generic target state context.
    It loads a list of detection tasks and automatically schedules, executes, and updates states based on each task's definition.
    """

    def __init__(self, ctx: ZContext):
        """
        Constructor
        """
        self.ctx: ZContext = ctx
        self.checker: TargetStateChecker = TargetStateChecker(ctx)

        self._check_lock = threading.Lock()

        # See code.
        self.tasks: List[DetectionTask] = [task for task in DETECTION_TASKS if task.enabled]

        # See code.
        self._last_check_times: Dict[str, float] = {task.task_id: 0 for task in self.tasks}
        self._current_intervals: Dict[str, float] = {task.task_id: task.interval for task in self.tasks}

    def init_auto_op(
            self,
            auto_op: AutoBattleOperator,
    ) -> None:
        """
        Action when loading the auto-battle operator
        """
        self._apply_config_intervals(
            auto_op.target_lock_interval,
            auto_op.abnormal_status_interval,
        )

    def _apply_config_intervals(self, target_lock_interval: float, abnormal_status_interval: float):
        """
        Use values from the battle config file to override the task's default interval
        """
        for task in self.tasks:
            if task.task_id == 'lock_on' and target_lock_interval > 0:
                task.interval = target_lock_interval
                # ，
                if 'interval_if_not_state' in task.dynamic_interval_config:
                    task.dynamic_interval_config['interval_if_not_state'] = target_lock_interval
                log.info(*log_pt('Loaded from config [Target Lock] detection interval: %(p0)ss', target_lock_interval))

            elif task.task_id == 'abnormal_statuses' and abnormal_status_interval > 0:
                task.interval = abnormal_status_interval
                log.info(*log_pt('Loaded from config [Abnormal State] detection interval: %(p0)ss', abnormal_status_interval))

        # See code.
        self._current_intervals: Dict[str, float] = {task.task_id: task.interval for task in self.tasks}

    def run_all_checks(self, screen: MatLike, screenshot_time: float):
        """
        Iterate through all detection tasks and execute tasks that are due.
        This is the main entry point of the module, called by the external unified battle loop every frame.
        """
        if not self._check_lock.acquire(blocking=False):
            return

        try:
            now = screenshot_time
            records_to_update: List[StateRecord] = []
            futures: Dict[Future, DetectionTask] = {}

            # See code.
            for task in self.tasks:
                interval = self._current_intervals[task.task_id]
                if interval <= 0:  # 0，
                    continue

                if now - self._last_check_times[task.task_id] >= interval:
                    self._last_check_times[task.task_id] = now
                    if task.is_async:
                        future = _target_context_executor.submit(self.checker.run_task, screen, task)
                        futures[future] = task
                    else:
                        cv_ctx, sync_results = self.checker.run_task(screen, task)
                        self._handle_results(records_to_update, sync_results, screenshot_time, task)

            # See code.
            for future, task in futures.items():
                try:
                    _cv_ctx, async_results = future.result(timeout=1)
                    self._handle_results(records_to_update, async_results, screenshot_time, task)
                except Exception:
                    log.error(*log_pt('Async detection task failed [task_id=%(p0)s]', task.task_id), exc_info=True)

            # See code.
            if records_to_update:
                self.ctx.auto_battle_context.state_record_service.batch_update_states(records_to_update)

        finally:
            self._check_lock.release()

    def _handle_results(self, records_list: List[StateRecord],
                        results: List[Tuple[str, Any]],
                        screenshot_time: float,
                        task: DetectionTask):
        """
        Handle results of synchronous or asynchronous tasks, including state transitions and dynamic interval adjustment
        """
        if not results:
            return

        # 1.
        for state_name, result in results:
            if isinstance(result, tuple) and len(result) == 2 and result[0] is True:
                # : result is (True, value)
                records_list.append(StateRecord(state_name, screenshot_time, value=result[1]))
            elif result is True:
                # See code.
                records_list.append(StateRecord(state_name, screenshot_time))
            elif result is None:
                # See code.
                records_list.append(StateRecord(state_name, is_clear=True))
            # elif result is False: ，

        # 2.
        dynamic_config = task.dynamic_interval_config
        if not dynamic_config:
            return

        state_to_watch = dynamic_config.get('state_to_watch')
        found_watched_state = False
        for state_name, result in results:
            if state_name == state_to_watch:
                # See code.
                if result is True or (isinstance(result, tuple) and result[0] is True):
                    self._current_intervals[task.task_id] = dynamic_config.get('interval_if_state', task.interval)
                    found_watched_state = True
                break  # See code.

        if not found_watched_state:
            # 'hit'， not_state
            self._current_intervals[task.task_id] = dynamic_config.get('interval_if_not_state', task.interval)

    def after_app_shutdown(self) -> None:
        """
        Operations after app shutdown: close all possible resource operations
        """
        _target_context_executor.shutdown(wait=False, cancel_futures=True)

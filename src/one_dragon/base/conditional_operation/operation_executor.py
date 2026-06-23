from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor, TimeoutError
from threading import Lock

from one_dragon.base.conditional_operation.atomic_op import AtomicOp
from one_dragon.utils import thread_utils
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log

# 1 1 2
_od_op_task_executor = ThreadPoolExecutor(thread_name_prefix='_od_op_task_executor', max_workers=4)


class OperationExecutor:

    def __init__(
        self,
        op_list: list[AtomicOp],
        trigger_time: float,
    ):
        """
        Instruction executor: manages how to execute/terminate a series of instructions.
        """
        self.op_list: list[AtomicOp] = op_list
        self.trigger_time: float = trigger_time  # See code.

        self.running: bool = False
        self._current_op: AtomicOp | None = None  # See code.
        self._async_ops: list[AtomicOp] = []  # See code.
        self._op_lock: Lock = Lock()  # stopop

    def run_async(self) -> Future:
        """
        Execute asynchronously.
        :return:
        """
        self.running = True
        future: Future = _od_op_task_executor.submit(self._run)
        future.add_done_callback(thread_utils.handle_future_result)
        return future

    def _run(self) -> bool:
        """
        Execute.
        :return: whether all instructions are completed
        """
        for idx in range(len(self.op_list)):
            with self._op_lock:
                if not self.running:
                    # stop
                    break
                self._current_op = self.op_list[idx]
                if self._current_op.async_op:
                    self._async_ops.append(self._current_op)
                future: Future = _od_op_task_executor.submit(self._current_op.execute)
                future.add_done_callback(thread_utils.handle_future_result)

            # ， stop()
            while not future.done():
                if not self.running:
                    break
                try:
                    future.result(timeout=0.05)
                except TimeoutError:
                    continue
                except Exception:
                    log.error(*log_nt('Command execution error'), exc_info=True)
                    break

            with self._op_lock:
                if not self.running:
                    # stop op
                    break
                self._current_op = None
                if self.running and idx == len(self.op_list) - 1:
                    self.running = False
                    return True

        return False

    def stop(self) -> bool:
        """
        Stop execution.
        :return: whether all instructions are completed before stopping
        """
        with self._op_lock:
            if not self.running:
                # _runop
                self._current_op = None
                self._async_ops.clear()
                return True

            self.running = False
            if self._current_op is not None:
                self._current_op.stop()
                self._current_op = None
            for op in self._async_ops:
                op.stop()
            self._async_ops.clear()
            return False

    @staticmethod
    def after_app_shutdown() -> None:
        """
        Cleanup after the entire script finishes running
        """
        _od_op_task_executor.shutdown(wait=False, cancel_futures=True)

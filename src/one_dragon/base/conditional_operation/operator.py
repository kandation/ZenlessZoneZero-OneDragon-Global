import time
from abc import abstractmethod
from concurrent.futures import Future, ThreadPoolExecutor
from functools import cached_property
from threading import Lock
from typing import Optional

from one_dragon.base.conditional_operation.atomic_op import AtomicOp
from one_dragon.base.conditional_operation.execution_info import ExecutionInfo
from one_dragon.base.conditional_operation.loader import ConditionalOperatorLoader
from one_dragon.base.conditional_operation.operation_def import OperationDef
from one_dragon.base.conditional_operation.operation_executor import (
    OperationExecutor,
)
from one_dragon.base.conditional_operation.scene import Scene
from one_dragon.base.conditional_operation.state_record_service import StateRecordService
from one_dragon.base.conditional_operation.state_recorder import StateRecord
from one_dragon.thread.atomic_int import AtomicInt
from one_dragon.utils import thread_utils
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt

# See code.
_od_conditional_op_executor = ThreadPoolExecutor(thread_name_prefix='od_conditional_op', max_workers=4)


class ConditionalOperator(ConditionalOperatorLoader):

    def __init__(
        self,
        sub_dir: list[str],
        template_name: str,
        operation_template_sub_dir: list[str],
        state_handler_template_sub_dir: list[str],
        state_record_service: StateRecordService,
        read_from_merged: bool = True,
    ):
        ConditionalOperatorLoader.__init__(
            self,
            sub_dir=sub_dir,
            template_name=template_name,
            operation_template_sub_dir=operation_template_sub_dir,
            state_handler_template_sub_dir=state_handler_template_sub_dir,
            read_from_merged=read_from_merged,
        )
        self.state_record_service: StateRecordService = state_record_service

        self.trigger_2_scene: dict[str, Scene] = {}  # See code.
        self.normal_scene: Scene | None = None  # See code.
        self.last_trigger_time: dict[int, float] = {}  # See code.

        self.is_running: bool = False  # See code.
        self.current_execution_info: ExecutionInfo | None = None  # See code.
        self.running_executor: OperationExecutor | None = None  # See code.
        self.running_executor_cnt: AtomicInt = AtomicInt()  # See code.
        
        self._inited: bool = False
        self._task_lock: Lock = Lock()

    def init(self) -> None:
        """
        Complete initialization process, can be called repeatedly
        """
        self._inited = False

        self.dispose()
        self.load()
        self.build()
        self.state_record_service.register_operator(self)

        self._inited = True

    def build(self) -> None:
        """
        self.load()
        """
        self.dispose()  # See code.
        self.trigger_2_scene = {}
        self.normal_scene = None
        self.last_trigger_time = {}

        for scene in self.scenes:
            scene.build(
                state_recorder_getter=self.state_record_service.get_state_recorder,
                op_getter=self.get_atomic_op,
            )
            if len(scene.triggers) > 0:
                for trigger in scene.triggers:
                    self.trigger_2_scene[trigger] = scene
            else:
                self.normal_scene = scene

    def dispose(self) -> None:
        """
        Dispose the operator
        """
        self.stop_running()
        self.state_record_service.unregister_operator(self)

    @abstractmethod
    def get_atomic_op(self, op_def: OperationDef) -> AtomicOp:
        """
        Get atomic operation, implemented by concrete subclasses
        """
        pass

    def start_running_async(self) -> bool:
        """
        Start running asynchronously.
        :return:
        """
        if not self._inited:
            log.error(*log_nt('Initialization incomplete, cannot run'))
            return False
        if self.is_running:
            return False

        self.is_running = True
        self.running_executor_cnt.set(0)  # bug

        if self.normal_scene is not None:
            future: Future = _od_conditional_op_executor.submit(self._normal_scene_loop)
            future.add_done_callback(thread_utils.handle_future_result)

        return True

    def _normal_scene_loop(self) -> None:
        """
        Main loop.
        :return:
        """
        normal_scene_id = id(self.normal_scene)
        while self.is_running:
            if self.running_executor_cnt.get() > 0:
                # See code.
                time.sleep(0.02)
                continue

            # log.debug('')
            to_sleep: Optional[float] = None

            # See code.
            with self._task_lock:
                if not self.is_running:
                    # stop_running
                    break

                trigger_time = time.time()
                last_trigger_time = self.last_trigger_time.get(normal_scene_id, 0)
                past_time = trigger_time - last_trigger_time
                if past_time < self.normal_scene.interval_seconds:
                    to_sleep = self.normal_scene.interval_seconds - past_time
                else:
                    new_execution_info = self.normal_scene.match_execution(trigger_time)
                    if new_execution_info is not None:
                        log.debug(*log_pt('Current scene main loop, current condition %(p0)s', new_execution_info.expr_display))
                        new_execution_info.priority = self.normal_scene.priority
                        self._emit_overlay_decision(
                            trigger="主循环",
                            expression=new_execution_info.expr_display,
                            status="MATCHED",
                            execution_info=new_execution_info,
                        )

                        self.current_execution_info = new_execution_info
                        self.running_executor = OperationExecutor(
                            op_list=new_execution_info.op_list,
                            trigger_time=trigger_time,
                        )
                        self.last_trigger_time[normal_scene_id] = trigger_time
                        self.running_executor_cnt.inc()
                        future = self.running_executor.run_async()
                        future.add_done_callback(self._on_task_done)

            if to_sleep is not None:
                # See code.
                time.sleep(to_sleep)
            else:  # See code.
                time.sleep(0.02)

    def _trigger_scene(self, state_name: str) -> None:
        """
        :param state_name: 
        :return:
        """
        if state_name not in self.trigger_2_scene:
            return
        scene = self.trigger_2_scene[state_name]
        trigger_scene_id = id(scene)

        # See code.
        with self._task_lock:
            if not self.is_running:
                # stop_running
                return

            trigger_time: float = time.time()  # See code.
            last_trigger_time = self.last_trigger_time.get(trigger_scene_id, 0)
            if trigger_time - last_trigger_time < scene.interval_seconds:  # See code.
                return

            new_execution_info = scene.match_execution(trigger_time)
            # new_execution_info，state，
            if new_execution_info is None:
                return
            new_execution_info.priority = scene.priority

            can_interrupt: bool = False
            if self.running_executor is not None:
                old_priority = self.current_execution_info.priority
                new_priority = new_execution_info.priority
                if old_priority is None:  # See code.
                    can_interrupt = True
                elif new_priority is not None and new_priority > old_priority:  # See code.
                    can_interrupt = True
            else:
                can_interrupt = True

            if not can_interrupt:  # See code.
                return

            # See code.
            self.running_executor_cnt.inc()
            # See code.
            self._stop_running_task()

            log.debug(*log_pt('Current scene %(p0)s, current condition %(p1)s', state_name, new_execution_info.expr_display))
            self._emit_overlay_decision(
                trigger=state_name,
                expression=new_execution_info.expr_display,
                status="TRIGGERED",
                execution_info=new_execution_info,
            )

            new_execution_info.trigger = state_name
            self.current_execution_info = new_execution_info
            self.running_executor = OperationExecutor(new_execution_info.op_list, trigger_time)
            self.last_trigger_time[trigger_scene_id] = trigger_time
            future = self.running_executor.run_async()
            future.add_done_callback(self._on_task_done)

    def stop_running(self) -> None:
        """
        Stop execution.
        :return:
        """
        # See code.
        with self._task_lock:
            self.is_running = False
            self._stop_running_task()

    def _stop_running_task(self) -> None:
        """
        self._task_lock 
        :return:
        """
        if self.running_executor is not None:
            finish = self.running_executor.stop()  # stopop
            if not finish:
                # finish=True  _on_task_done
                # finish=False 。_on_task_done
                self.running_executor_cnt.dec()
            self.running_executor = None

    def _on_task_done(self, future: Future) -> None:
        """
        After a series of command tasks are completed
        """
        with self._task_lock:  # _running_trigger_cnt
            try:
                result = future.result()
                if result:  # See code.
                    self.running_executor_cnt.dec()
            except Exception:  # run_asynccallback
                pass

    @cached_property
    def usage_states(self) -> set[str]:
        """
        init
        Returns:
            set[str]:
        """
        states: set[str] = set()
        if self.normal_scene is not None:
            states = states.union(self.normal_scene.usage_states)
        if self.trigger_2_scene is not None:
            for event_id, scene in self.trigger_2_scene.items():
                states.add(event_id)
                states = states.union(scene.usage_states)
        return states

    def batch_update_states(self, state_records: list[StateRecord]) -> None:
        """
        Callback after batch updating multiple states.
        Then check whether a corresponding scene needs to be triggered; states cleared are not triggered.
        Only the one with the highest priority is triggered.
        If multiple have the same priority, one is triggered randomly.
        If no scene needs to be triggered, check whether the currently running instruction should be interrupted; if so, interrupt.
        :param state_records: list of state records
        :return:
        """
        if not self.is_running:
            return

        top_priority_scene: Optional[Scene] = None
        top_priority_state: Optional[str] = None

        for state_record in state_records:
            state_name = state_record.state_name
            state_recorder = self.state_record_service.get_state_recorder(state_name)
            if state_recorder is None:
                continue
            if state_record.is_clear:
                continue

            # See code.
            scene = self.trigger_2_scene.get(state_name)
            if scene is None:
                continue

            replace = False
            if top_priority_scene is None:
                replace = True
            elif top_priority_scene.priority is None:  # See code.
                replace = True
            elif scene.priority is None:  # See code.
                pass
            elif scene.priority > top_priority_scene.priority:  # See code.
                replace = True

            if replace:
                top_priority_scene = scene
                top_priority_state = state_name

        # See code.
        if top_priority_state is not None:
            future: Future = _od_conditional_op_executor.submit(self._trigger_scene, top_priority_state)
            future.add_done_callback(thread_utils.handle_future_result)
        else:
            # See code.
            with self._task_lock:
                interrupt: bool = False
                if (self.running_executor is not None and self.running_executor.running
                        and self.current_execution_info.interrupt_cal_tree is not None):
                    now = time.time()
                    if self.current_execution_info.interrupt_cal_tree.in_time_range(now):
                        interrupt = True
                        log.debug(*log_nt('Compound interrupt condition met, executing interrupt'))
                if interrupt:
                    self._stop_running_task()
                    self._emit_overlay_timeline(
                        category="decision",
                        title=gt(Lng.UI_K_F51E40BAFC),
                        detail="复合中断条件满足",
                        level="WARNING",
                        ttl_seconds=30.0,
                    )

    def _emit_overlay_decision(
        self,
        trigger: str,
        expression: str,
        status: str,
        execution_info: ExecutionInfo,
    ) -> None:
        bus = self._get_overlay_debug_bus()
        if bus is None:
            return

        op_name = self._op_list_summary(execution_info)
        try:
            from one_dragon.base.operation.overlay_debug_bus import (
                DecisionTraceItem,
                TimelineItem,
            )
        except Exception:
            return

        bus.add_decision(
            DecisionTraceItem(
                source=self.__class__.__name__,
                trigger=trigger,
                expression=expression,
                operation=op_name,
                status=status,
                ttl_seconds=40.0,
            )
        )
        bus.add_timeline(
            TimelineItem(
                category="decision",
                title=trigger,
                detail=f"{expression} -> {op_name} [{status}]",
                level="INFO",
                ttl_seconds=40.0,
            )
        )

    def _emit_overlay_timeline(
        self,
        category: str,
        title: str,
        detail: str,
        level: str,
        ttl_seconds: float,
    ) -> None:
        bus = self._get_overlay_debug_bus()
        if bus is None:
            return
        try:
            from one_dragon.base.operation.overlay_debug_bus import TimelineItem
        except Exception:
            return
        bus.add_timeline(
            TimelineItem(
                category=category,
                title=title,
                detail=detail,
                level=level,
                ttl_seconds=ttl_seconds,
            )
        )

    @staticmethod
    def _op_list_summary(execution_info: ExecutionInfo) -> str:
        names = [getattr(op, "op_name", "-") for op in execution_info.op_list[:3]]
        if len(execution_info.op_list) > 3:
            names.append("...")
        return " | ".join(str(i) for i in names) if names else "-"

    def _get_overlay_debug_bus(self):
        owner = getattr(self, "ctx", None)
        if owner is not None:
            if hasattr(owner, "overlay_debug_bus"):
                return owner.overlay_debug_bus
            nested = getattr(owner, "ctx", None)
            if nested is not None and hasattr(nested, "overlay_debug_bus"):
                return nested.overlay_debug_bus
        return None

    @staticmethod
    def after_app_shutdown() -> None:
        """
        Cleanup after the entire script finishes running
        """
        _od_conditional_op_executor.shutdown(wait=False, cancel_futures=True)

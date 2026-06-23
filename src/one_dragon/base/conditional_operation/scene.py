from functools import cached_property
from typing import Any, Callable

from one_dragon.base.conditional_operation.atomic_op import AtomicOp
from one_dragon.base.conditional_operation.execution_info import ExecutionInfo
from one_dragon.base.conditional_operation.operation_def import OperationDef
from one_dragon.base.conditional_operation.state_handler import StateHandler
from one_dragon.base.conditional_operation.state_recorder import StateRecorder


class Scene:

    def __init__(
        self,
        data: dict[str, Any]
    ):
        self.original_data: dict[str, Any] = data
        self.priority: int | None = data.get("priority")  # ；None
        self.triggers: list[str] = data.get("triggers", [])  # See code.
        self.interval_seconds: float = data.get("interval", 0.5)  # ()
        self.handlers: list[StateHandler] = [
            StateHandler(i)
            for i in data.get("handlers", [])
        ]

        # TODO
        for k in data.keys():
            if k not in ["priority", 'triggers', 'interval', 'handlers']:
                raise ValueError(f'未知字段 {k}')

    def set_handlers(self, handlers: list[StateHandler]) -> None:
        """
        Args:
            handlers:
        """
        self.handlers = handlers
        self.original_data["handlers"] = [i.original_data for i in handlers]

    def build(
        self,
        state_recorder_getter: Callable[[str], StateRecorder],
        op_getter: Callable[[OperationDef], AtomicOp],
    ) -> None:
        """
        Build the scene
        """
        for handler in self.handlers:
            handler.build(
                state_recorder_getter=state_recorder_getter,
                op_getter=op_getter,
            )

    @cached_property
    def usage_states(self) -> set[str]:
        """
        All states required by the current scene
        """
        states: set[str] = set()
        for trigger in self.triggers:
            states.add(trigger)

        for handler in self.handlers:
            states = states.union(handler.usage_states)

        return states

    def match_execution(self, trigger_time: float) -> ExecutionInfo | None:
        """
        Args:
            trigger_time: 

        Returns:
        """
        for handler in self.handlers:
            info = handler.match_execution(trigger_time)
            if info is not None:
                return info

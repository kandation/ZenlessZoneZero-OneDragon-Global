from functools import cached_property

from one_dragon.base.conditional_operation.atomic_op import AtomicOp
from one_dragon.base.conditional_operation.state_cal_tree import StateCalNode


class ExecutionInfo:

    def __init__(
        self,
        op_list: list[AtomicOp],
        interrupt_cal_tree: StateCalNode | None = None,
    ):
        """
        Save information related to the triggered operation
        """
        self.trigger: str | None = None  # See code.
        self.interrupt_cal_tree: StateCalNode | None = interrupt_cal_tree  # See code.
        self.priority: int | None = None  # ；None

        self.op_list: list[AtomicOp] = op_list  # See code.
        self.state_list: list[str] = []  # states

    def add_state(self, state: str, display_name: str | None = None) -> None:
        """
        Args:
            state: 
            display_name:
        """
        if display_name is not None:
            self.state_list.append(display_name)
        else:
            self.state_list.append(state)

    @cached_property
    def expr_display(self) -> str:
        return ' ← '.join(self.state_list) if self.state_list else '/'

    @cached_property
    def priority_display(self) -> str:
        return '无优先级' if self.priority is None else str(self.priority)

    @cached_property
    def trigger_display(self) -> str:
        return '主循环' if self.trigger is None else self.trigger

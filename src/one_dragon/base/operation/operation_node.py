from collections.abc import Callable
from typing import Optional

from one_dragon.base.operation.operation_base import OperationBase
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.i18n import t


class OperationNode:
    """One step in an Operation graph. ``node_id`` is the stable graph key (not localized)."""

    def __init__(
        self,
        node_id: str,
        op_method: Optional[Callable[[OperationBase], OperationRoundResult]] = None,
        op: Optional[OperationBase] = None,
        retry_on_op_fail: bool = False,
        wait_after_op: Optional[float] = None,
        timeout_seconds: Optional[float] = None,
        is_start_node: bool = False,
        node_max_retry_times: int = 3,
        mute: bool = False,
        screenshot_before_round: bool = True,
        save_status: bool = False,
    ) -> None:
        self.node_id: str = node_id
        self.op_method = op_method
        self.op = op
        self.retry_on_op_fail = retry_on_op_fail
        self.wait_after_op = wait_after_op
        self.timeout_seconds = timeout_seconds
        self.is_start_node = is_start_node
        self.node_max_retry_times = node_max_retry_times
        self.mute = mute
        self.screenshot_before_round = screenshot_before_round
        self.save_status = save_status

    @property
    def display_name(self) -> str:
        """Localized label for logs and notifications."""
        return t(self.node_id)

    @property
    def cn(self) -> str:
        """Graph id alias kept for compatibility with existing Operation code."""
        return self.node_id


def operation_node(
    node_id: str,
    retry_on_op_fail: bool = False,
    wait_after_op: Optional[float] = None,
    timeout_seconds: Optional[float] = None,
    is_start_node: bool = False,
    node_max_retry_times: int = 3,
    mute: bool = False,
    screenshot_before_round: bool = True,
    save_status: bool = False,
):
    """Decorator: attach an OperationNode to a handler method."""

    def decorator(func):
        node = OperationNode(
            node_id=node_id,
            op_method=func,
            retry_on_op_fail=retry_on_op_fail,
            wait_after_op=wait_after_op,
            timeout_seconds=timeout_seconds,
            is_start_node=is_start_node,
            node_max_retry_times=node_max_retry_times,
            mute=mute,
            screenshot_before_round=screenshot_before_round,
            save_status=save_status,
        )
        setattr(func, 'operation_node_annotation', node)
        return func

    return decorator

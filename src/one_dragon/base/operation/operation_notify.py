from __future__ import annotations

from collections.abc import Callable
from enum import Enum
from typing import TYPE_CHECKING

from one_dragon.base.config.notify_config import NotifyDetailMode, NotifyLifecycleMode
from one_dragon.base.operation.notify_pool import NotifyPoolItem
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from one_dragon.i18n import Lng

if TYPE_CHECKING:
    from one_dragon.base.operation.application_base import Application
    from one_dragon.base.operation.operation import Operation
    from one_dragon.base.operation.operation_node import OperationNode


class NotifyTiming(Enum):
    """Notification trigger timing enum"""
    PREVIOUS_DONE = 'previous_done'
    CURRENT_DONE = 'current_done'
    CURRENT_SUCCESS = 'current_success'
    CURRENT_FAIL = 'current_fail'


def _get_app_info(operation: Operation) -> tuple[str | None, str | None]:
    """
    Get the associated app ID and name from the Operation instance.

    Args:
        operation: Operation instance.

    Returns:
        (app_id, app_name) tuple, returns (None, None) if not available.
    """
    # run_context
    app_id = operation.ctx.run_context.current_app_id
    if app_id is None:
        return None, None

    # See code.
    try:
        app_name = operation.ctx.run_context.get_application_name(app_id)
        return app_id, app_name
    except Exception:
        return app_id, None


def _is_notify_enabled(operation: Operation) -> bool:
    """
    Determine whether the notification master switch is enabled.

    Args:
        operation: Operation instance.

    Returns:
        bool: Whether the notification master switch is enabled.
    """
    return operation.ctx.notify_config.enable_notify


def _get_lifecycle_mode(operation: Operation, app_id: str) -> str:
    """
    Get the application lifecycle notification mode.
    """
    if not _is_notify_enabled(operation):
        return NotifyLifecycleMode.OFF.value.value

    return operation.ctx.notify_config.get_app_lifecycle_mode(app_id)


def _get_detail_mode(operation: Operation, app_id: str) -> str:
    """
    Get the node detail notification mode.
    """
    if not _is_notify_enabled(operation):
        return NotifyDetailMode.OFF.value.value

    return operation.ctx.notify_config.get_app_detail_mode(app_id)


def send_application_notify(app: Application, status: bool | None) -> None:
    """
    Push application running status notifications externally.

    Lifecycle notifications and node detail notifications are parallel configurations:
        - Lifecycle configuration determines whether to send start/end messages
        - Node merge configuration determines whether to merge and send node messages when the application ends

    Args:
        app: Application instance
        status: True=success, False=failure, None=start
    """
    app_id = app.app_id
    lifecycle_mode = _get_lifecycle_mode(app, app_id)
    detail_mode = _get_detail_mode(app, app_id)
    if lifecycle_mode == NotifyLifecycleMode.OFF.value.value and detail_mode != NotifyDetailMode.MERGE.value.value:
        return

    if status is None and lifecycle_mode != NotifyLifecycleMode.START_AND_FINISH.value.value:
        return

    # See code.
    if status is True:
        status_text = gt(Lng.OP_SUCCESS)
    elif status is False:
        status_text = gt(Lng.OP_K_ACD5CB847A)
    else:  # status is None
        status_text = gt(Lng.OP_K_A3E3B88377)  # See code.
    try:
        app_name = app.ctx.run_context.get_application_name(app_id)
    except Exception:
        app_name = app.op_name
    app_name = gt(app_name)
    message = f"{gt(Lng.OP_K_0E46D8D6B7)}「{app_name}」{gt(Lng.OP_K_4C763BB67E)}{status_text}"

    if status is None:
        # -
        app.ctx.push_service.push_async(
            title=app.ctx.notify_config.title,
            content=message,
        )
        return

    pool = app.ctx.run_context.notify_pool

    if detail_mode == NotifyDetailMode.MERGE.value.value and len(pool) > 0:
        # : ，。
        items = pool.items
        if lifecycle_mode != NotifyLifecycleMode.OFF.value.value:
            items = [NotifyPoolItem(content=message), *items]
        app.ctx.push_service.push_merged_async(
            title=app.ctx.notify_config.title,
            items=items,
        )
    elif lifecycle_mode != NotifyLifecycleMode.OFF.value.value:
        app.ctx.push_service.push_async(
            title=app.ctx.notify_config.title,
            content=message,
            image=pool.last_image,
        )
    else:
        return


class NodeNotifyDesc:
    """
    Operation node notification descriptor.

    Used via the @node_notify decorator to mark the notifications that a node needs to send.

    Note: The decorator only handles metadata annotation; the execution framework will read
    func.operation_notify_annotation at appropriate lifecycle hooks and invoke the corresponding notification function.
    """

    def __init__(
            self,
            when: NotifyTiming,
            custom_message: str | None = None,
            send_image: bool = True,
            detail: bool = False,
    ) -> None:
        self.when: NotifyTiming = when
        self.custom_message: str | None = custom_message
        self.send_image: bool = send_image
        self.detail: bool = detail


def node_notify(
    when: NotifyTiming,
    custom_message: str | None = None,
    send_image: bool = True,
    detail: bool = False,
) -> Callable[[Callable], Callable]:
    """
    Decorator for attaching notification metadata to an operation node function.

    Usage example:
        @node_notify(when=NotifyTiming.CURRENT_DONE)        # Send notification after node completion
        @node_notify(detail=True)                           # Show node name and return status
        @node_notify(custom_message='Process complete')      # Add custom message
        @node_notify(send_image=False)                      # Do not send screenshot

    Args:
        when: Notification trigger timing
            - PREVIOUS_DONE: Send after previous node completion (shows previous node info)
            - CURRENT_DONE: Send after current node completion (regardless of success/failure)
            - CURRENT_SUCCESS: Send only after current node succeeds
            - CURRENT_FAIL: Send only after current node fails
        custom_message: Custom additional message
        send_image: Whether to send a screenshot
        detail: Whether to show detailed info (node name and status)

    Automatic behavior:
        - Screenshot uses last_screenshot at node execution time
        - PREVIOUS_DONE notification is sent at the end stage of the previous node
        - Other notifications are sent at the end stage of the current node
        - Can decorate the same function multiple times for multiple timing notifications
    """

    def decorator(func: Callable) -> Callable:
        if not hasattr(func, 'operation_notify_annotation'):
            func.operation_notify_annotation = []
        lst: list[NodeNotifyDesc] = func.operation_notify_annotation
        lst.append(NodeNotifyDesc(
            when=when,
            custom_message=custom_message,
            send_image=send_image,
            detail=detail,
        ))
        return func

    return decorator


def send_node_notify(
    operation: Operation,
    round_result: OperationRoundResult,
    current_node: OperationNode | None = None,
    next_node: OperationNode | None = None
) -> None:
    """
    Send node-level notifications and collect them into the notification pool.

    Node detail notification modes:
        - OFF: Do not process node notifications
        - ERROR_ONLY: Send immediately only on failure nodes
        - ALL: Send each node immediately
        - MERGE: Collect node messages, send merged when application ends

    Args:
        operation: Operation instance
        round_result: OperationRoundResult instance
        current_node: The currently executing node
        next_node: The next node to execute
    """
    pool = operation.ctx.run_context.notify_pool
    if not _is_notify_enabled(operation) or current_node is None:
        return

    app_id, app_name = _get_app_info(operation)
    detail_mode = (
        NotifyDetailMode.ALL.value.value
        if app_id is None
        else operation.ctx.notify_config.get_app_detail_mode(app_id)
    )
    app_lifecycle_mode = (
        NotifyLifecycleMode.FINISH_ONLY.value.value
        if app_id is None
        else operation.ctx.notify_config.get_app_lifecycle_mode(app_id)
    )
    current_fail = round_result.is_fail

    should_collect_details = detail_mode != NotifyDetailMode.OFF.value.value
    if detail_mode == NotifyDetailMode.ERROR_ONLY.value.value and not current_fail:
        should_collect_details = False

    should_keep_lifecycle_image = (
        operation.ctx.push_service.push_config.send_image
        and app_lifecycle_mode != NotifyLifecycleMode.OFF.value.value
    )

    if not should_collect_details:
        if should_keep_lifecycle_image:
            pool.max_images = 1
            pool.add(content='', image=operation.last_screenshot)
        return

    # See code.
    current_notify_list: list[NodeNotifyDesc] = []
    next_notify_list: list[NodeNotifyDesc] = []

    # See code.
    if current_node.op_method is not None:
        current_notify_list = getattr(current_node.op_method, 'operation_notify_annotation', [])

    # See code.
    if next_node is not None and next_node.op_method is not None:
        next_notify_list = getattr(next_node.op_method, 'operation_notify_annotation', [])

    # See code.
    all_notifications: list[NodeNotifyDesc] = []

    # PREVIOUS_DONE
    for desc in current_notify_list:
        if desc.when == NotifyTiming.PREVIOUS_DONE:
            continue
        if desc.when == NotifyTiming.CURRENT_SUCCESS and current_fail:
            continue
        if desc.when == NotifyTiming.CURRENT_FAIL and not current_fail:
            continue
        all_notifications.append(desc)

    # PREVIOUS_DONE
    for desc in next_notify_list:
        if desc.when == NotifyTiming.PREVIOUS_DONE:
            all_notifications.append(desc)

    if not all_notifications:
        return

    detail = False
    send_image = False
    custom_message = ''

    for desc in all_notifications:
        if desc.detail:
            detail = True

        if desc.send_image:
            send_image = True

        if desc.custom_message:
            custom_message += f'\n{desc.custom_message}'

    # See code.
    if app_name is None:
        app_name = operation.op_name

    app_name = gt(app_name)
    node_name = gt(current_node.cn)

    result = gt(Lng.OP_K_ACD5CB847A) if current_fail else gt(Lng.OP_SUCCESS)

    message = (f"{gt(Lng.OP_K_0E46D8D6B7)}「{app_name}」"
               f"{gt(Lng.OP_K_3BF3C0A8D6)}「{node_name}」\n"
               f"{gt(Lng.OP_K_4C763BB67E)}「{result}」")

    if detail:
        status = round_result.status
        message += f"{gt(Lng.OP_K_3FEA7CA76C)}「{status}」" if status else ''

    if custom_message:
        message += custom_message

    image = operation.last_screenshot if send_image else None

    # See code.
    pool.add(content=message, image=image)

    should_send_all_nodes = detail_mode == NotifyDetailMode.ALL.value.value
    should_send_fail_notify = current_fail and (
        detail_mode == NotifyDetailMode.ERROR_ONLY.value.value
        or (
            detail_mode == NotifyDetailMode.MERGE.value.value
            and operation.ctx.notify_config.merge_error_immediate_notify
        )
    )
    should_send_now = should_send_all_nodes or should_send_fail_notify

    if should_send_now:
        operation.ctx.push_service.push_async(
            title=operation.ctx.notify_config.title,
            content=message,
            image=image,
        )

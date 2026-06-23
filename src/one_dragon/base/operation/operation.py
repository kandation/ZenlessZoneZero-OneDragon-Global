from __future__ import annotations

import difflib
import inspect
import time
from collections.abc import Callable
from functools import cached_property
from typing import TYPE_CHECKING, Any, ClassVar

import numpy as np
from cv2.typing import MatLike

from one_dragon.base.geometry.point import Point
from one_dragon.base.matcher.match_result import MatchResultList
from one_dragon.base.matcher.ocr import ocr_utils
from one_dragon.base.operation.application.application_run_context import (
    ApplicationRunContextStateEventEnum,
)
from one_dragon.base.operation.operation_base import OperationBase, OperationResult
from one_dragon.base.operation.operation_edge import OperationEdge, OperationEdgeDesc
from one_dragon.base.operation.operation_node import OperationNode
from one_dragon.base.operation.operation_notify import send_node_notify
from one_dragon.base.operation.operation_round_result import (
    OperationRoundResult,
    OperationRoundResultEnum,
)
from one_dragon.base.screen import screen_utils
from one_dragon.base.screen.screen_area import ScreenArea
from one_dragon.base.screen.screen_utils import FindAreaResultEnum, OcrClickResultEnum
from one_dragon.utils import debug_utils, str_utils
from one_dragon.i18n import Lng, resolve_display_text, translate_status
from one_dragon.i18n.ocr_text import ocr_text
from one_dragon.utils.log_i18n import format_log_message, log_nt, log_pt
from one_dragon.utils.log_utils import log

if TYPE_CHECKING:
    from one_dragon.base.operation.one_dragon_context import OneDragonContext


class NodeStateProxy:
    """Proxy for node metadata and the latest round result."""

    def __init__(self, node: OperationNode | None, result: OperationRoundResult | None = None):
        self.node = node
        self.result = result

    @property
    def name(self) -> str | None:
        """Stable node id (gettext key)."""
        return self.node.cn if self.node is not None else None

    @property
    def status(self) -> str | None:
        """
        Return status of the node
        """
        return self.result.status if self.result is not None else None

    @property
    def data(self) -> Any | None:
        """
        Return data of the node
        """
        return self.result.data if self.result is not None else None

    @property
    def is_success(self) -> bool:
        """
        Whether the node succeeded
        """
        return self.result.is_success if self.result is not None else False

    @property
    def is_fail(self) -> bool:
        """
        Whether the node failed
        """
        return self.result.is_fail if self.result is not None else False


class Operation(OperationBase):

    STATUS_TIMEOUT: ClassVar[str] = Lng.STATUS_K_795856E214
    STATUS_SCREEN_UNKNOWN: ClassVar[str] = Lng.STATUS_K_4C13A4CFEF

    def __init__(
            self,
            ctx: OneDragonContext,
            node_max_retry_times: int = 3,
            op_name: str = '',
            timeout_seconds: float = -1,
            op_callback: Callable[[OperationResult], None] | None = None,
            need_check_game_win: bool = True,
            op_to_enter_game: OperationBase | None = None
    ):
        """
        Initialize an operation instance.

        Args:
            ctx: OneDragonContext instance for managing operation state.
            node_max_retry_times: Max retry times per node. Default is 3.
            op_name: Operation name. Default is ''.
            timeout_seconds: Operation timeout (seconds). Default is -1 (no timeout).
            op_callback: Callback function after operation completion. Default is None.
            need_check_game_win: Whether to check the game window. Default is True.
            op_to_enter_game: Operation instance for entering the game. Default is None.
        """
        OperationBase.__init__(self)

        # See code.
        self.ctx: OneDragonContext = ctx
        """上下文"""

        self.op_name: str = op_name
        """指令名称"""

        self.node_max_retry_times: int = node_max_retry_times
        """每个节点可以重试的次数"""

        self.timeout_seconds: float = timeout_seconds
        """指令超时时间"""

        self.op_callback: Callable[[OperationResult], None] | None = op_callback
        """指令结束后的回调"""

        self.need_check_game_win: bool = need_check_game_win
        """是否检测游戏窗口"""

        self.op_to_enter_game: OperationBase | None = op_to_enter_game
        """用于打开游戏的指令"""

        # See code.
        self._node_map: dict[str, OperationNode] = {}
        """节点集合 key=节点名称 value=节点"""

        self._node_edges_map: dict[str, list[OperationEdge]] = {}
        """节点的边集合 key=节点名称 value=从该节点出发的边列表"""

        self._start_node: OperationNode | None = None
        """起始节点 初始化后才会有"""

        # See code.
        self.operation_start_time: float = 0
        """指令开始执行的时间"""

        self.pause_start_time: float = 0
        """本次暂停开始的时间 on_pause时填入"""

        self.current_pause_time: float = 0
        """本次暂停的总时间 on_resume时填入"""

        self.pause_total_time: float = 0
        """暂停的总时间"""

        self.round_start_time: float = 0
        """本轮指令的开始时间"""

        self._current_node_start_time: float | None = None
        """当前节点的开始运行时间"""

        self._current_node: OperationNode | None = None
        """当前执行的节点"""

        self._previous_node: OperationNode | None = None
        """上一个执行的节点"""

        self._previous_round_result: OperationRoundResult | None = None
        """上一个执行节点的结果"""

        self.node_clicked: bool = False
        """本节点是否已经完成了点击"""

        self.node_retry_times: int = 0
        """当前节点的重试次数"""

        self.last_screenshot: np.ndarray | None = None
        """上一次的截图 用于出错时保存"""

        self.last_screenshot_time: float = 0
        """上一次截图的时间"""

        self.node_status: dict[str, NodeStateProxy] = {}
        """已保存节点状态的字典"""

    def _init_before_execute(self):
        """
        Initialize execution state before the operation starts.

        This method resets execution-related properties and sets up event listeners.
        Should be called before each operation execution.
        """
        now = time.time()

        # See code.
        self._init_network()

        # See code.
        self.operation_start_time: float = now
        self.pause_start_time: float = now
        self.current_pause_time: float = 0
        self.pause_total_time: float = 0
        self.round_start_time: float = 0

        # See code.
        self.node_retry_times = 0
        self.node_clicked = False
        self._current_node_start_time = now
        self._previous_round_result = None
        self.node_status.clear()

        self.ctx.sync_ocr_text_language()

        # See code.
        self.ctx.run_context.event_bus.unlisten_all_event(self)
        self.ctx.run_context.event_bus.listen_event(ApplicationRunContextStateEventEnum.PAUSE, self._on_pause)
        self.ctx.run_context.event_bus.listen_event(ApplicationRunContextStateEventEnum.RESUME, self._on_resume)

        self.handle_init()

    def _analyse_node_annotations(self) -> tuple[OperationNode, list[OperationNode], list[OperationEdge]]:
        """
        Returns:
            tuple[OperationNode, list[OperationNode], list[OperationEdge]]:
        """
        start_node: OperationNode | None = None
        node_list: list[OperationNode] = []
        edge_list: list[OperationEdge] = []

        node_name_map: dict[str, OperationNode] = {}
        edge_desc_list: list[OperationEdgeDesc] = []

        for name, method in inspect.getmembers(self, predicate=inspect.ismethod):
            # @operation_node
            node: OperationNode = getattr(method, 'operation_node_annotation', None)
            if node is None:
                # @operation_node ，，
                continue

            node_name_map[node.cn] = node
            node_list.append(node)
            if node.is_start_node:
                if start_node is not None and start_node.cn != node.cn:
                    raise ValueError(f'存在多个起始节点 {start_node.cn} {node.cn}')
                start_node = node

            # @node_from
            edges: list[OperationEdgeDesc] = getattr(method, 'operation_edge_annotation', None)
            if edges is None:
                continue
            for edge in edges:
                edge.node_to_name = node.cn
                edge_desc_list.append(edge)

        for edge_desc in edge_desc_list:
            node_from = node_name_map.get(edge_desc.node_from_name, None)
            if node_from is None:
                raise ValueError('找不到节点 %s' % edge_desc.node_from_name)
            node_to = node_name_map.get(edge_desc.node_to_name, None)
            if node_to is None:
                raise ValueError('找不到节点 %s' % edge_desc.node_to_name)

            new_node = OperationEdge(
                node_from,
                node_to,
                success=edge_desc.success,
                status=edge_desc.status,
                ignore_status=edge_desc.ignore_status
            )
            edge_list.append(new_node)

        return start_node, node_list, edge_list

    def _init_network(self) -> None:
        """
        Initialize the operation node network.

        This method builds the operation graph by:
        1. Adding nodes and edges from annotations
        2. Adding nodes and edges from subclass implementations
        3. Building internal data structures for graph traversal
        4. Determining the starting node
        """
        # See code.
        self._node_edges_map.clear()
        self._node_map.clear()

        start_node, node_list, edge_list = self._analyse_node_annotations()

        # See code.
        for node in node_list:
            self._add_node(node)

        # See code.
        op_in_map: dict[str, int] = {}  # See code.
        for edge in edge_list:
            from_id = edge.node_from.cn
            if from_id not in self._node_edges_map:
                self._node_edges_map[from_id] = []
            self._node_edges_map[from_id].append(edge)

            to_id = edge.node_to.cn
            if to_id not in op_in_map:
                op_in_map[to_id] = 0
            op_in_map[to_id] = op_in_map[to_id] + 1

        if start_node is None:  # See code.
            # 0
            for node in node_list:
                if op_in_map.get(node.cn, 0) == 0:
                    if start_node is not None and start_node.cn != node.cn:
                        raise ValueError(f'存在多个起始节点 {start_node.cn} {node.cn}')
                    start_node = node

        if start_node is None:
            raise ValueError('找不到起始节点')

        start_node = self._add_check_game_node(start_node)
        # See code.
        self._start_node = start_node
        self._current_node = start_node
        self._previous_node = None
        self._previous_round_result = None

    def _add_check_game_node(self, start_node: OperationNode) -> OperationNode:
        """
        Args:
            start_node: 

        Returns:
            OperationNode:
        """
        if self.need_check_game_win and start_node is not None:
            check_game_window = OperationNode(Lng.OP_K_C64C0A02ED, lambda _: self.check_game_window(), screenshot_before_round=False)
            self._add_node(check_game_window)

            open_and_enter_game = OperationNode(Lng.OP_K_9BD8FAD4CA, lambda _: self.open_and_enter_game(), screenshot_before_round=False)
            self._add_node(open_and_enter_game)

            no_game_edge = OperationEdge(check_game_window, open_and_enter_game, success=False)
            with_game_edge = OperationEdge(check_game_window, start_node)
            enter_game_edge = OperationEdge(open_and_enter_game, start_node)

            self._node_edges_map[check_game_window.cn] = [no_game_edge, with_game_edge]
            self._node_edges_map[open_and_enter_game.cn] = [enter_game_edge]

            start_node = check_game_window

        return start_node

    def _add_node(self, node: OperationNode):
        """
        Args:
            node:
        """
        if node.cn in self._node_map:
            raise ValueError(f'存在重复的节点 {node.cn}')
        self._node_map[node.cn] = node

    def check_game_window(self) -> OperationRoundResult:
        """
        Check if the game window is ready.

        Returns:
            OperationRoundResult: Success if the game window is ready, otherwise failure.
        """
        if self.ctx.is_game_window_ready:
            return self.round_success()
        else:
            return self.round_fail(format_log_message(
                'Game window not open: %(title)s',
                title=self.ctx.controller.game_win.win_title,
            ))

    def open_and_enter_game(self) -> OperationRoundResult:
        """
        Open and enter the game.

        Returns:
            OperationRoundResult: Based on the result of the game entry operation.
        """
        if self.op_to_enter_game is None:
            return self.round_fail('未提供打开游戏方式')
        else:
            return self.round_by_op_result(self.op_to_enter_game.execute())

    def handle_init(self):
        """
        Handle initialization before execution.

        This method should be implemented by subclasses for custom initialization.
        Note: Initialization should be comprehensive so that the operation can be reused.
        """
        pass

    def execute(self) -> OperationResult:
        """
        Execute the operation in a loop until completion.

        Returns:
            OperationResult: Final result of the operation execution.
        """
        try:
            self._init_before_execute()
        except Exception:
            log.error(*log_nt('Initialization failed'), exc_info=True)
            return self.op_fail('初始化失败')

        op_result: OperationResult | None = None
        while True:
            self.round_start_time = time.time()
            if self.timeout_seconds != -1 and self.operation_usage_time >= self.timeout_seconds:
                op_result = self.op_fail(Operation.STATUS_TIMEOUT)
                break
            if self.ctx.run_context.is_context_stop:
                op_result = self.op_fail('人工结束')
                break
            elif self.ctx.run_context.is_context_pause:
                time.sleep(1)
                continue

            try:
                round_result: OperationRoundResult = self._execute_one_round()
                if (self._current_node is None
                        or (self._current_node is not None and not self._current_node.mute)
                ):
                    node_name = 'none' if self._current_node is None else self._current_node.display_name
                    from_node_name = 'none' if self._previous_node is None else self._previous_node.display_name
                    round_result_status = 'none' if round_result is None else translate_status(
                        round_result.status, round_result.status_display,
                    )
                    if (self._current_node is not None
                            and self._current_node.mute
                        and (round_result.result == OperationRoundResultEnum.WAIT or round_result.result == OperationRoundResultEnum.RETRY)):
                        pass
                    else:
                        arrow = f"{from_node_name} -> {node_name}" if self._previous_node is not None else node_name
                        log.info(*log_nt('%(p0)s node %(p1)s returned status %(p2)s', p0=self.display_name, p1=arrow, p2=round_result_status))
                    self._emit_overlay_round_trace(
                        from_node_name=from_node_name,
                        node_name=node_name,
                        status_text=round_result_status,
                    )
                if self.ctx.run_context.is_context_pause:  # See code.
                    self._on_pause()
            except Exception as e:
                round_result: OperationRoundResult = self.round_retry('Exception')
                if self.last_screenshot is not None:
                    file_name = self.save_screenshot()
                    log.error(*log_nt('%(p0)s execution error, related screenshot saved to %(p1)s', p0=self.display_name, p1=file_name), exc_info=True)
                else:
                    log.error(*log_nt('%(p0)s execution error', p0=self.display_name), exc_info=True)
                self._emit_overlay_timeline(
                    category="node",
                    title=self.display_name,
                    detail=f"异常: {type(e).__name__}",
                    level="ERROR",
                    ttl_seconds=60.0,
                )
            self._emit_overlay_round_perf((time.time() - self.round_start_time) * 1000.0)

            # See code.
            if round_result.result == OperationRoundResultEnum.RETRY:
                self.node_retry_times += 1
                if self.node_retry_times <= self.node_max_retry_times:
                    continue
                else:
                    round_result.result = OperationRoundResultEnum.FAIL
            else:
                self.node_retry_times = 0

            if round_result.result == OperationRoundResultEnum.WAIT:
                continue

            # See code.
            next_node = self._get_next_node(round_result)

            # See code.
            send_node_notify(self, round_result, self._current_node, next_node)

            if next_node is None:  # See code.
                if round_result.result == OperationRoundResultEnum.SUCCESS:
                    op_result = self.op_success(round_result.status, round_result.data)
                    break
                elif round_result.result == OperationRoundResultEnum.FAIL:
                    op_result = self.op_fail(round_result.status, round_result.data)
                    break
                else:
                    log.error(*log_nt('%(p0)s execution result error %(p1)s', p0=self.display_name, p1=op_result))
                    op_result = self.op_fail(round_result.status)
                    break
            else:  # See code.
                self._previous_round_result = round_result
                self._previous_node = self._current_node
                self._current_node = next_node
                self._reset_status_for_new_node()  # See code.
                continue

        self.after_operation_done(op_result)
        return op_result

    def _execute_one_round(self) -> OperationRoundResult:
        """
        Execute one round of the current operation node.

        Returns:
            OperationRoundResult: Result of executing the current node.
        """
        if self._current_node is None:
            return self.round_fail('当前节点为空')

        if self._current_node.timeout_seconds is not None \
                and self._current_node_start_time is not None \
                and time.time() - self._current_node_start_time > self._current_node.timeout_seconds:
            return self.round_fail(Operation.STATUS_TIMEOUT)

        self.node_max_retry_times = self._current_node.node_max_retry_times

        if self._current_node.op_method is not None:
            if self._current_node.screenshot_before_round:
                self.screenshot()
            current_round_result: OperationRoundResult = self._current_node.op_method(self)
        elif self._current_node.op is not None:
            op_result = self._current_node.op.execute()
            current_round_result = self.round_by_op_result(op_result,
                                                           retry_on_fail=self._current_node.retry_on_op_fail,
                                                           wait=self._current_node.wait_after_op)
        else:
            return self.round_fail('节点处理函数和指令都没有设置')

        # save_status
        if self._current_node.save_status and current_round_result.result in (
            OperationRoundResultEnum.SUCCESS, OperationRoundResultEnum.FAIL
        ):
            self.node_status[self._current_node.cn] = NodeStateProxy(self._current_node, current_round_result)

        return current_round_result

    def _get_next_node(self, current_round_result: OperationRoundResult):
        """
        Find the next node based on the current round result.

        Args:
            current_round_result: Result of the current round execution.

        Returns:
            OperationNode or None: The next node to execute, or None if there is no next node.
        """
        if self._current_node is None:
            return None
        edges = self._node_edges_map.get(self._current_node.cn)
        if edges is None or len(edges) == 0:  # See code.
            return None

        next_node_id: str | None = None
        final_next_node_id: str | None = None  # See code.
        for edge in edges:
            if edge.success != (current_round_result.result == OperationRoundResultEnum.SUCCESS):
                continue

            if edge.ignore_status:
                final_next_node_id = edge.node_to.cn

            if edge.status is None and current_round_result.status is None:
                next_node_id = edge.node_to.cn
                break
            elif edge.status is None or current_round_result.status is None:
                continue
            elif edge.status == current_round_result.status:
                next_node_id = edge.node_to.cn
                break

        if next_node_id is not None:
            return self._node_map[next_node_id]
        elif final_next_node_id is not None:
            return self._node_map[final_next_node_id]
        else:
            return None

    def _reset_status_for_new_node(self) -> None:
        """
        Reset status when entering a new node.

        This method initializes node-specific state for the next node.
        """
        self.node_retry_times = 0  # See code.
        self._current_node_start_time = time.time()  # See code.
        self.node_clicked = False  # See code.

    def _on_pause(self, e=None):
        """
        Callback triggered when the operation is paused.

        Note: Since the operation may still be executing when pause is triggered,
        _execute_one_round checks the pause state and triggers on_pause again
        to ensure the pause callback takes effect correctly.
        Subclasses should ensure multiple triggers do not cause issues.

        Args:
            e: Event parameter (optional).
        """
        if self.ctx.run_context.is_context_running:
            return
        self.current_pause_time = 0
        self.pause_start_time = time.time()
        self.handle_pause()

    def handle_pause(self) -> None:
        """
        Handle pause processing.

        This method should be implemented by subclasses for custom pause handling.
        """
        pass

    def _on_resume(self, e=None):
        """
        Callback triggered when the operation resumes.

        Args:
            e: Event parameter (optional).
        """
        if not self.ctx.run_context.is_context_running:
            return
        self.current_pause_time = time.time() - self.pause_start_time
        self.pause_total_time += self.current_pause_time
        self._current_node_start_time += self.current_pause_time
        self.handle_resume()

    def handle_resume(self) -> None:
        """
        Handle resume processing.

        This method should be implemented by subclasses for custom resume handling.
        """
        pass

    @property
    def operation_usage_time(self) -> float:
        """
        Get the operation execution time (excluding pause time).

        Returns:
            float: Actual execution time (seconds).
        """
        return time.time() - self.operation_start_time - self.pause_total_time

    def screenshot(self):
        """
        Captures a screenshot and stores it in memory.

        This method wraps the screenshot functionality and saves the last screenshot in memory for error handling.

        Returns:
            np.ndarray: The screenshot image.
        """
        self.last_screenshot_time, self.last_screenshot = self.ctx.controller.screenshot()
        return self.last_screenshot

    def save_screenshot(self, prefix: str | None = None) -> str:
        """
        Saves the last screenshot and masks the UID.

        Args:
            prefix: Optional prefix for the filename. Defaults to the class name.

        Returns:
            str: The file path of the saved screenshot.
        """
        if self.last_screenshot is None:
            return ''
        if prefix is None:
            prefix = self.__class__.__name__
        return debug_utils.save_debug_image(self.last_screenshot, prefix=prefix)

    @cached_property
    def display_name(self) -> str:
        """
        Gets the display name for this operation.

        Returns:
            str: The formatted display name.
        """
        return format_log_message(
            'Operation [ %(name)s ]',
            name=resolve_display_text(self.op_name),
        )

    def after_operation_done(self, result: OperationResult):
        """
        Handles post-operation processing.

        Args:
            result: The final operation result.
        """
        self.ctx.unlisten_all_event(self)
        if result.success:
            log.info(*log_nt('%(p0)s execution succeeded, returned status %(p1)s', p0=self.display_name, p1=translate_status(result.status, Lng.OP_SUCCESS)))
        else:
            log.error(*log_nt('%(p0)s execution failed, returned status %(p1)s', p0=self.display_name, p1=translate_status(result.status, Lng.OP_K_ACD5CB847A)))
        self._emit_overlay_timeline(
            category="operation",
            title=self.display_name,
            detail=f"完成: {translate_status(result.status, Lng.OP_SUCCESS if result.success else Lng.OP_K_ACD5CB847A)}",
            level="INFO" if result.success else "ERROR",
            ttl_seconds=90.0,
        )

        if self.op_callback is not None:
            self.op_callback(result)

    def _emit_overlay_round_trace(self, from_node_name: str, node_name: str, status_text: str) -> None:
        arrow = f"{from_node_name} -> {node_name}" if from_node_name != "none" else node_name
        self._emit_overlay_timeline(
            category="node",
            title=self.display_name,
            detail=f"{arrow} => {status_text}",
            level="INFO",
            ttl_seconds=45.0,
        )
        self._emit_overlay_decision(
            source="operation",
            trigger=from_node_name,
            expression=node_name,
            operation=self.op_name,
            status=status_text,
            ttl_seconds=45.0,
        )

    def _emit_overlay_decision(
        self,
        source: str,
        trigger: str,
        expression: str,
        operation: str,
        status: str,
        ttl_seconds: float,
    ) -> None:
        bus = getattr(self.ctx, "overlay_debug_bus", None)
        if bus is None:
            return
        try:
            from one_dragon.base.operation.overlay_debug_bus import DecisionTraceItem
        except Exception:
            return
        bus.add_decision(
            DecisionTraceItem(
                source=source,
                trigger=str(trigger or "-"),
                expression=str(expression or "-"),
                operation=str(operation or "-"),
                status=str(status or "-"),
                ttl_seconds=ttl_seconds,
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
        bus = getattr(self.ctx, "overlay_debug_bus", None)
        if bus is None:
            return
        try:
            from one_dragon.base.operation.overlay_debug_bus import TimelineItem
        except Exception:
            return
        bus.add_timeline(
            TimelineItem(
                category=category,
                title=str(title or "-"),
                detail=str(detail or "-"),
                level=level,
                ttl_seconds=ttl_seconds,
            )
        )

    def _emit_overlay_round_perf(self, elapsed_ms: float) -> None:
        bus = getattr(self.ctx, "overlay_debug_bus", None)
        if bus is None:
            return
        try:
            from one_dragon.base.operation.overlay_debug_bus import PerfMetricSample
        except Exception:
            return
        bus.add_performance(
            PerfMetricSample(
                metric="operation_round_ms",
                value=float(elapsed_ms),
                unit="ms",
                ttl_seconds=20.0,
                meta={"operation": self.op_name},
            )
        )

    def round_success(self, status: str | None = None, data: Any = None,
                      wait: float | None = None, wait_round_time: float | None = None) -> OperationRoundResult:
        """
        Creates a successful round result.

        Args:
            status: Optional status message. Defaults to None.
            data: Optional return data. Defaults to None.
            wait: Wait time in seconds. Defaults to None.
            wait_round_time: Wait until the round time reaches this value; ignored if wait is set. Defaults to None.

        Returns:
            OperationRoundResult: A success result with the specified parameters.
        """
        self._after_round_wait(wait=wait, wait_round_time=wait_round_time)
        return OperationRoundResult(result=OperationRoundResultEnum.SUCCESS, status=status, data=data)

    def round_wait(self, status: str | None = None, data: Any = None,
                   wait: float | None = None, wait_round_time: float | None = None) -> OperationRoundResult:
        """
        Creates a wait round result.

        Args:
            status: Optional status message. Defaults to None.
            data: Optional return data. Defaults to None.
            wait: Wait time in seconds. Defaults to None.
            wait_round_time: Wait until the round time reaches this value; ignored if wait is set. Defaults to None.

        Returns:
            OperationRoundResult: A wait result with the specified parameters.
        """
        self._after_round_wait(wait=wait, wait_round_time=wait_round_time)
        return OperationRoundResult(result=OperationRoundResultEnum.WAIT, status=status, data=data)

    def round_retry(self, status: str | None = None, data: Any = None,
                    wait: float | None = None, wait_round_time: float | None = None) -> OperationRoundResult:
        """
        Creates a retry round result.

        Args:
            status: Optional status message. Defaults to None.
            data: Optional return data. Defaults to None.
            wait: Wait time in seconds. Defaults to None.
            wait_round_time: Wait until the round time reaches this value; ignored if wait is set. Defaults to None.

        Returns:
            OperationRoundResult: A retry result with the specified parameters.
        """
        self._after_round_wait(wait=wait, wait_round_time=wait_round_time)
        return OperationRoundResult(result=OperationRoundResultEnum.RETRY, status=status, data=data)

    def round_fail(self, status: str | None = None, data: Any = None,
                   wait: float | None = None, wait_round_time: float | None = None) -> OperationRoundResult:
        """
        Creates a failed round result.

        Args:
            status: Optional status message. Defaults to None.
            data: Optional return data. Defaults to None.
            wait: Wait time in seconds. Defaults to None.
            wait_round_time: Wait until the round time reaches this value; ignored if wait is set. Defaults to None.

        Returns:
            OperationRoundResult: A failure result with the specified parameters.
        """
        self._after_round_wait(wait=wait, wait_round_time=wait_round_time)
        return OperationRoundResult(result=OperationRoundResultEnum.FAIL, status=status, data=data)

    def _after_round_wait(self, wait: float | None = None, wait_round_time: float | None = None):
        """
        Wait after each round of operation.

        Args:
            wait: Wait time in seconds. Defaults to None.
            wait_round_time: Wait until the round time reaches this value; ignored if wait is set. Defaults to None.
        """
        if wait is not None and wait > 0:
            time.sleep(wait)
        elif wait_round_time is not None and wait_round_time > 0:
            to_wait = wait_round_time - (time.time() - self.round_start_time)
            if to_wait > 0:
                time.sleep(to_wait)

    def round_by_op_result(self, op_result: OperationResult, status: str | None = None, retry_on_fail: bool = False,
                           wait: float | None = None, wait_round_time: float | None = None) -> OperationRoundResult:
        """
        Gets the current round result based on the operation result.

        Args:
            op_result: The operation result to convert.
            status: Optional status override. If provided, this value takes precedence over op_result.status. Defaults to None.
            retry_on_fail: Whether to retry on failure. Defaults to False.
            wait: Wait time in seconds. Defaults to None.
            wait_round_time: Wait until the round time reaches this value; ignored if wait is set. Defaults to None.

        Returns:
            OperationRoundResult: The converted round result.
        """
        # status  op_result.status
        status = status if status is not None else op_result.status

        if op_result.success:
            return self.round_success(status=status, data=op_result.data, wait=wait,
                                      wait_round_time=wait_round_time)
        elif retry_on_fail:
            return self.round_retry(status=status, data=op_result.data, wait=wait,
                                    wait_round_time=wait_round_time)
        else:
            return self.round_fail(status=status, data=op_result.data, wait=wait,
                                   wait_round_time=wait_round_time)

    def round_by_find_and_click_area(
        self,
        screen: MatLike | None = None,
        screen_name: str | None = None,
        area_name: str | None = None,
        pre_delay: float = 0.3,
        success_wait: float | None = None,
        success_wait_round: float | None = None,
        retry_wait: float | None = None,
        retry_wait_round: float | None = None,
        until_find_all: list[tuple[str, str]] = None,
        until_not_find_all: list[tuple[str, str]] = None,
        crop_first: bool = True,
        center_x: bool = False,
    ) -> OperationRoundResult:
        """
        Finds and clicks a target area on the screen.

        Args:
            screen: The screenshot image. Defaults to None (will take a new screenshot).
            screen_name: The screen name. Defaults to None.
            area_name: The area name. Defaults to None.
            pre_delay: Pre-click wait time in seconds. Defaults to 0.3 seconds.
            success_wait: Wait time after success in seconds. Defaults to None.
            success_wait_round: Wait after success until round time reaches this value; ignored if success_wait is set. Defaults to None.
            retry_wait: Wait time after failure in seconds. Defaults to None.
            retry_wait_round: Wait after failure until round time reaches this value; ignored if retry_wait is set. Defaults to None.
            until_find_all: Click until all targets are found [(screen, area)]. Defaults to None.
            until_not_find_all: Click until all targets are not found [(screen, area)]. Defaults to None.
            crop_first: Whether to crop first before text recognition when passing an area.
            center_x: Whether to always use the game center x-coordinate when clicking the template area.

        Returns:
            OperationRoundResult: The click result.
        """
        if screen is None:
            screen = self.last_screenshot

        if screen_name is None or area_name is None:
            return self.round_fail('未指定画面区域')

        if until_find_all is not None and self.node_clicked:
            all_found: bool = True
            for (until_screen_name, until_area_name) in until_find_all:
                result = screen_utils.find_area(
                    ctx=self.ctx,
                    screen=screen,
                    screen_name=until_screen_name,
                    area_name=until_area_name,
                    crop_first=crop_first,
                )
                if result != FindAreaResultEnum.TRUE:
                    all_found = False
                    break

            if all_found:
                return self.round_success(status=area_name, wait=success_wait, wait_round_time=success_wait_round)

        if until_not_find_all is not None and self.node_clicked:
            any_found: bool = False
            for (until_screen_name, until_area_name) in until_not_find_all:
                result = screen_utils.find_area(
                    ctx=self.ctx,
                    screen=screen,
                    screen_name=until_screen_name,
                    area_name=until_area_name,
                    crop_first=crop_first,
                )
                if result == FindAreaResultEnum.TRUE:
                    any_found = True
                    break

            if not any_found:
                return self.round_success(status=area_name, wait=success_wait, wait_round_time=success_wait_round)

        time.sleep(pre_delay)
        click = screen_utils.find_and_click_area(
            ctx=self.ctx,
            screen=screen,
            screen_name=screen_name,
            area_name=area_name,
            crop_first=crop_first,
            center_x=center_x,
        )
        if click == OcrClickResultEnum.OCR_CLICK_SUCCESS:
            self.node_clicked = True
            self.update_screen_after_operation(screen_name, area_name)
            if until_find_all is None and until_not_find_all is None:
                return self.round_success(status=area_name, wait=success_wait, wait_round_time=success_wait_round)
            else:
                return self.round_wait(status=area_name, wait=success_wait, wait_round_time=success_wait_round)
        elif click == OcrClickResultEnum.OCR_CLICK_NOT_FOUND:
            return self.round_retry(status=f'未找到 {area_name}', wait=retry_wait, wait_round_time=retry_wait_round)
        elif click == OcrClickResultEnum.OCR_CLICK_FAIL:
            return self.round_retry(status=f'点击失败 {area_name}', wait=retry_wait, wait_round_time=retry_wait_round)
        elif click == OcrClickResultEnum.AREA_NO_CONFIG:
            return self.round_fail(status=f'区域未配置 {area_name}')
        else:
            return self.round_retry(status=Lng.STATUS_K_903B25F64E, wait=retry_wait, wait_round_time=retry_wait_round)

    def round_by_find_area(
        self,
        screen: MatLike,
        screen_name: str,
        area_name: str,
        success_wait: float | None = None,
        success_wait_round: float | None = None,
        retry_wait: float | None = None,
        retry_wait_round: float | None = None,
        crop_first: bool = True,
    ) -> OperationRoundResult:
        """
        Checks whether the target area can be found on the screen.

        Args:
            screen: The screenshot image.
            screen_name: The screen name.
            area_name: The area name.
            success_wait: Wait time after success in seconds. Defaults to None.
            success_wait_round: Wait after success until round time reaches this value; ignored if success_wait is set. Defaults to None.
            retry_wait: Wait time after failure in seconds. Defaults to None.
            retry_wait_round: Wait after failure until round time reaches this value; ignored if retry_wait is set. Defaults to None.
            crop_first: Whether to crop first before text recognition when passing an area.

        Returns:
            OperationRoundResult: The match result.
        """
        result = screen_utils.find_area(
            ctx=self.ctx,
            screen=screen,
            screen_name=screen_name,
            area_name=area_name,
            crop_first=crop_first,
        )
        if result == FindAreaResultEnum.AREA_NO_CONFIG:
            return self.round_fail(status=f'区域未配置 {area_name}')
        elif result == FindAreaResultEnum.TRUE:
            return self.round_success(status=area_name, wait=success_wait, wait_round_time=success_wait_round)
        else:
            return self.round_retry(status=f'未找到 {area_name}', wait=retry_wait, wait_round_time=retry_wait_round)

    def round_by_find_area_binary(
        self,
        screen: MatLike,
        screen_name: str,
        area_name: str,
        binary_threshold: int = 127,
        success_wait: float | None = None,
        success_wait_round: float | None = None,
        retry_wait: float | None = None,
        retry_wait_round: float | None = None,
        crop_first: bool = True,
    ) -> OperationRoundResult:
        """
        Checks whether the target area can be found on the screen using a binary image.

        Args:
            screen: The screenshot image.
            screen_name: The screen name.
            area_name: The area name.
            binary_threshold: The binary threshold. Defaults to 127.
            success_wait: Wait time after success in seconds. Defaults to None.
            success_wait_round: Wait after success until round time reaches this value; ignored if success_wait is set. Defaults to None.
            retry_wait: Wait time after failure in seconds. Defaults to None.
            retry_wait_round: Wait after failure until round time reaches this value; ignored if retry_wait is set. Defaults to None.
            crop_first: Whether to crop first before recognition when passing an area.

        Returns:
            OperationRoundResult: The match result.
        """
        result = screen_utils.find_area_binary(
            ctx=self.ctx,
            screen=screen,
            screen_name=screen_name,
            area_name=area_name,
            binary_threshold=binary_threshold,
            crop_first=crop_first,
        )
        if result == FindAreaResultEnum.AREA_NO_CONFIG:
            return self.round_fail(status=f'区域未配置 {area_name}')
        elif result == FindAreaResultEnum.TRUE:
            return self.round_success(status=area_name, wait=success_wait, wait_round_time=success_wait_round)
        else:
            return self.round_retry(status=f'未找到 {area_name}', wait=retry_wait, wait_round_time=retry_wait_round)

    def scroll_area(
            self,
            screen_name: str | None = None,
            area_name: str | None = None,
            direction: str = 'down',
            start_ratio: float = 0.9,
            end_ratio: float = 0.1,
    ) -> None:
        """
        Scrolls the screen within the specified area.

        Args:
            screen_name: The screen name. Defaults to None.
            area_name: The area name. Defaults to None.
            direction: The scroll direction. 'down' means scroll down (swipe from bottom to top), 'up' means scroll up (swipe from top to bottom).
            start_ratio: The start position ratio (from the top). Defaults to 0.9, i.e., 10% from the bottom of the area.
            end_ratio: The end position ratio (from the top). Defaults to 0.1, i.e., 10% from the top of the area.
        """
        if screen_name is None or area_name is None:
            return

        area = self.ctx.screen_loader.get_area(screen_name, area_name)
        if area is None:
            return

        screen_utils.scroll_area(self.ctx, area, direction, start_ratio, end_ratio)

    def round_by_click_area(
            self, screen_name: str, area_name: str, click_left_top: bool = False,
            pre_delay: float = 0.0,
            success_wait: float | None = None, success_wait_round: float | None = None,
            retry_wait: float | None = None, retry_wait_round: float | None = None
    ) -> OperationRoundResult:
        """
        Clicks on a specific area.

        Args:
            screen_name: The screen name.
            area_name: The area name.
            click_left_top: Whether to click the top-left corner. Defaults to False.
            pre_delay: Pre-click wait time in seconds. Defaults to 0.0 seconds.
            success_wait: Wait time after success in seconds. Defaults to None.
            success_wait_round: Wait after success until round time reaches this value; ignored if success_wait is set. Defaults to None.
            retry_wait: Wait time after failure in seconds. Defaults to None.
            retry_wait_round: Wait after failure until round time reaches this value; ignored if retry_wait is set. Defaults to None.

        Returns:
            OperationRoundResult: The click result.
        """
        area = self.ctx.screen_loader.get_area(screen_name, area_name)
        if area is None:
            return self.round_fail(status=f'区域未配置 {area_name}')

        if click_left_top:
            to_click = area.left_top
        else:
            to_click = area.center
        time.sleep(pre_delay)
        click = self.ctx.controller.click(pos=to_click, pc_alt=area.pc_alt, gamepad_key=area.gamepad_key)
        if click:
            self.update_screen_after_operation(screen_name, area_name)
            return self.round_success(status=area_name, wait=success_wait, wait_round_time=success_wait_round)
        else:
            return self.round_retry(status=f'点击失败 {area_name}', wait=retry_wait, wait_round_time=retry_wait_round)

    def round_by_ocr_and_click(
        self,
        screen: np.ndarray,
        target_cn: str,
        area: ScreenArea | None = None,
        lcs_percent: float = 0.5,
        pre_delay: float = 0.3,
        success_wait: float | None = None,
        success_wait_round: float | None = None,
        retry_wait: float | None = None,
        retry_wait_round: float | None = None,
        color_range: list[list[int]] | None = None,
        offset: Point | None = None,
        crop_first: bool = True,
        remove_whitespace: bool = False,
    ) -> OperationRoundResult:
        """
        Use OCR to find the target text in the area and click.

        Args:
            screen: Game screenshot.
            target_cn: Target text to find.
            area: Target area to search. Default is None (search whole screen).
            crop_first: Whether to crop first before text recognition when area is provided.
            lcs_percent: Text matching threshold. Default is 0.5.
            pre_delay: Wait time before clicking (seconds). Default is 0.3 seconds.
            success_wait: Wait time after success (seconds). Default is None.
            success_wait_round: Wait until round time reaches this value after success, ignored if success_wait is set. Default is None.
            retry_wait: Wait time after failure (seconds). Default is None.
            retry_wait_round: Wait until round time reaches this value after failure, ignored if retry_wait is set. Default is None.
            color_range: Color range for text matching. Default is None.
            offset: Click position offset. Default is None.
            remove_whitespace: Whether to clean whitespace before text matching. Default is False.

        Returns:
            OperationRoundResult: Click result.
        """
        if color_range is None and area is not None:
            color_range = area.color_range
        ocr_result_map = self.ctx.ocr_service.get_ocr_result_map(
            image=screen,
            rect=area.rect if area is not None else None,
            color_range=color_range,
            crop_first=crop_first,
        )
        if remove_whitespace:
            # ，
            target_cn = str_utils.remove_whitespace(target_cn)
            # OCR：
            # ，
            ocr_result_map = {
                str_utils.remove_whitespace(key): val
                for key, val in ocr_result_map.items()
            }

        to_click: Point | None = None
        ocr_result_list: list[str] = []
        mrl_list: list[MatchResultList] = []

        for ocr_result, mrl in ocr_result_map.items():
            if mrl.max is None:
                continue
            ocr_result_list.append(ocr_result)
            mrl_list.append(mrl)

        results = difflib.get_close_matches(ocr_text(target_cn), ocr_result_list, n=1)
        if results is None or len(results) == 0:
            return self.round_retry(f'找不到 {target_cn}', wait=retry_wait, wait_round_time=retry_wait_round)

        for result in results:
            idx: int = ocr_result_list.index(result)
            ocr_result = ocr_result_list[idx]
            mrl = mrl_list[idx]
            if str_utils.find_by_lcs(ocr_text(target_cn), ocr_result, percent=lcs_percent):
                to_click = mrl.max.center
                break

        if to_click is None:
            return self.round_retry(f'找不到 {target_cn}', wait=retry_wait, wait_round_time=retry_wait_round)

        if offset is not None:
            to_click = to_click + offset

        time.sleep(pre_delay)
        click = self.ctx.controller.click(to_click)
        if click:
            return self.round_success(target_cn, wait=success_wait, wait_round_time=success_wait_round)
        else:
            return self.round_retry(f'点击 {target_cn} 失败', wait=retry_wait, wait_round_time=retry_wait_round)

    def round_by_ocr_and_click_by_priority(
        self,
        target_cn_list: list[str],
        screen: MatLike | None = None,
        ignore_cn_list: list[str] | None = None,
        area: ScreenArea | None = None,
        pre_delay: float = 0.3,
        success_wait: float | None = None,
        success_wait_round: float | None = None,
        retry_wait: float | None = None,
        retry_wait_round: float | None = None,
        color_range: list[list[int]] | None = None,
        offset: Point | None = None,
        crop_first: bool = True,
    ) -> OperationRoundResult:
        '''
        OCR。

        Args:
            screen: 。
            target_cn_list: 。
            ignore_cn_list: 。，["", ""]"*1"""，""。None。
            area: 。None。
            crop_first:  
            pre_delay: （）。0.3。
            success_wait: （）。None。
            success_wait_round: ，success_wait。None。
            retry_wait: （）。None。
            retry_wait_round: ，retry_wait。None。
            color_range: 。None。
            offset: 。None。

        Returns:
            OperationRoundResult: 。
        '''
        if screen is None:
            screen = self.last_screenshot

        if color_range is None and area is not None:
            color_range = area.color_range
        ocr_result_map = self.ctx.ocr_service.get_ocr_result_map(
            image=screen,
            rect=area.rect if area is not None else None,
            color_range=color_range,
            crop_first=crop_first,
        )

        match_word, match_word_mrl = ocr_utils.match_word_list_by_priority(
            ocr_result_map,
            target_cn_list,
            ignore_list=ignore_cn_list
        )
        if match_word is not None and match_word_mrl is not None and match_word_mrl.max is not None:
            to_click = match_word_mrl.max.center

            if offset is not None:
                to_click = to_click + offset

            time.sleep(pre_delay)
            self.ctx.controller.click(to_click)
            return self.round_success(status=match_word, wait=success_wait, wait_round_time=success_wait_round)

        return self.round_retry(status=Lng.STATUS_K_12C6D6D445, wait=retry_wait, wait_round_time=retry_wait_round)

    def round_by_ocr_and_click_with_action(
        self,
        target_action_list: list[tuple[str, OperationRoundResultEnum]],
        screen: MatLike | None = None,
        area: ScreenArea | None = None,
        pre_delay: float = 0.3,
        success_wait: float | None = None,
        success_wait_round: float | None = None,
        wait_wait: float | None = None,
        wait_wait_round: float | None = None,
        retry_wait: float | None = None,
        retry_wait_round: float | None = None,
        color_range: list[list[int]] | None = None,
        offset: Point | None = None,
        crop_first: bool = True,
    ) -> OperationRoundResult:
        """
        OCR，。

        Args:
            target_action_list: 。。
                 (, OperationRoundResultEnum)。
                : SUCCESS（）、WAIT（）、RETRY（）。
                : [('', OperationRoundResultEnum.SUCCESS), ('', OperationRoundResultEnum.WAIT)]
            screen: 。None（ last_screenshot）。
            area: 。None（）。
            crop_first:  。True。
            pre_delay: （）。0.3。
            success_wait:  SUCCESS （）。None。
            success_wait_round:  SUCCESS 。None。
            wait_wait:  WAIT （）。None。
            wait_wait_round:  WAIT 。None。
            retry_wait: （）。None。
            retry_wait_round: 。None。
            color_range: 。None。
            offset: 。None。

        Returns:
            OperationRoundResult: 。
        """
        if screen is None:
            screen = self.last_screenshot

        if color_range is None and area is not None:
            color_range = area.color_range

        ocr_result_map = self.ctx.ocr_service.get_ocr_result_map(
            image=screen,
            rect=area.rect if area is not None else None,
            color_range=color_range,
            crop_first=crop_first,
        )

        # See code.
        target_cn_list = [target for target, _ in target_action_list]
        action_map = dict(target_action_list)

        match_word, match_word_mrl = ocr_utils.match_word_list_by_priority(
            ocr_result_map,
            target_cn_list,
        )

        if match_word is not None and match_word_mrl is not None and match_word_mrl.max is not None:
            to_click = match_word_mrl.max.center
            if offset is not None:
                to_click = to_click + offset

            time.sleep(pre_delay)
            self.ctx.controller.click(to_click)

            action = action_map.get(match_word, OperationRoundResultEnum.SUCCESS)
            if action == OperationRoundResultEnum.WAIT:
                return self.round_wait(status=match_word, wait=wait_wait, wait_round_time=wait_wait_round)
            elif action == OperationRoundResultEnum.RETRY:
                return self.round_retry(status=match_word, wait=retry_wait, wait_round_time=retry_wait_round)
            else:  # SUCCESS
                return self.round_success(status=match_word, wait=success_wait, wait_round_time=success_wait_round)

        return self.round_retry(status=Lng.STATUS_K_12C6D6D445, wait=retry_wait, wait_round_time=retry_wait_round)

    def round_by_ocr(
        self,
        screen: np.ndarray,
        target_cn: str,
        area: ScreenArea | None = None,
        lcs_percent: float = 0.5,
        success_wait: float | None = None, success_wait_round: float | None = None,
        retry_wait: float | None = None, retry_wait_round: float | None = None,
        color_range: list[list[int]] | None = None,
    ) -> OperationRoundResult:
        """
        Use OCR to find the target text in the area.

        Args:
            screen: Game screenshot.
            target_cn: Target text to find.
            area: Target area to search. Default is None.
            lcs_percent: Text matching threshold. Default is 0.5.
            success_wait: Wait time after success (seconds). Default is None.
            success_wait_round: Wait until round time reaches this value after success, ignored if success_wait is set. Default is None.
            retry_wait: Wait time after failure (seconds). Default is None.
            retry_wait_round: Wait until round time reaches this value after failure, ignored if retry_wait is set. Default is None.
            color_range: Color range for text matching. Default is None.

        Returns:
            OperationRoundResult: Matching result.
        """
        if screen_utils.find_by_ocr(self.ctx, screen, target_cn,
                                    lcs_percent=lcs_percent,
                                    area=area, color_range=color_range):
            return self.round_success(target_cn, wait=success_wait, wait_round_time=success_wait_round)
        else:
            return self.round_retry(f'找不到 {target_cn}', wait=retry_wait, wait_round_time=retry_wait_round)

    def round_by_goto_screen(self, screen: np.ndarray | None = None, screen_name: str | None = None,
                             success_wait: float | None = None, success_wait_round: float | None = None,
                             retry_wait: float | None = 1, retry_wait_round: float | None = None) -> OperationRoundResult:
        """
        Navigate from the current screen to the target screen.

        Args:
            screen: Game screenshot. Default is None (will take a new screenshot).
            screen_name: Target screen name. Default is None.
            success_wait: Wait time after success (seconds). Default is None.
            success_wait_round: Success wait time minus current round execution time. Default is None.
            retry_wait: Wait time on failure (seconds). Default is 1.
            retry_wait_round: Failure wait time minus current round execution time. Default is None.

        Returns:
            OperationRoundResult: Navigation result.
        """
        if screen is None:
            screen = self.last_screenshot

        current_screen_name = screen_utils.get_match_screen_name(self.ctx, screen)
        self.ctx.screen_loader.update_current_screen_name(current_screen_name)
        if current_screen_name is None:
            return self.round_retry(Operation.STATUS_SCREEN_UNKNOWN, wait=retry_wait, wait_round_time=retry_wait_round)
        log.debug(*log_pt('Current screen %(p0)s', current_screen_name))
        if current_screen_name == screen_name:
            return self.round_success(current_screen_name, wait=success_wait, wait_round_time=success_wait_round)

        route = self.ctx.screen_loader.get_screen_route(current_screen_name, screen_name)
        if route is None or not route.can_go:
            return self.round_fail(f'无法从 {current_screen_name} 前往 {screen_name}')

        result = self.round_by_find_and_click_area(screen, current_screen_name, route.node_list[0].from_area)
        if result.is_success:
            self.ctx.screen_loader.update_current_screen_name(route.node_list[0].to_screen)
            return self.round_wait(result.status, wait=retry_wait, wait_round_time=retry_wait_round)
        else:
            return self.round_retry(result.status, wait=retry_wait, wait_round_time=retry_wait_round)

    def update_screen_after_operation(self, screen_name: str, area_name: str) -> None:
        """
        Try to update the current screen after clicking an area.

        Args:
            screen_name: Screen name.
            area_name: Area name.
        """
        area = self.ctx.screen_loader.get_area(screen_name, area_name)
        if area.goto_list is not None and len(area.goto_list) > 0:
            self.ctx.screen_loader.update_current_screen_name(area.goto_list[0])

    def check_and_update_current_screen(
        self,
        screen: np.ndarray | None = None,
        screen_name_list: list[str] | None = None,
        crop_first: bool = True,
    ) -> str:
        """
        Identify the name of the current screen and save it.

        Args:
            screen: Game screenshot. Default is None.
            screen_name_list: If provided, only check screens in this list. Default is None.
            crop_first: Whether to crop first before text recognition.

        Returns:
            str: Screen name.
        """
        if screen is None:
            screen = self.last_screenshot
        current_screen_name = screen_utils.get_match_screen_name(
            self.ctx,
            screen,
            screen_name_list=screen_name_list,
            crop_first=crop_first,
        )
        self.ctx.screen_loader.update_current_screen_name(current_screen_name)
        return current_screen_name

    def check_screen_with_can_go(self, screen: np.ndarray, screen_name: str) -> tuple[str, bool]:
        """
        Identify the current screen name and determine if it can go to the target screen.

        Args:
            screen: Game screenshot.
            screen_name: Target screen name.

        Returns:
            tuple[str, bool]: Current screen name and whether it can go to the target screen.
        """
        current_screen_name = self.check_and_update_current_screen(screen)
        route = self.ctx.screen_loader.get_screen_route(current_screen_name, screen_name)
        can_go = current_screen_name == screen_name or (route is not None and route.can_go)
        return current_screen_name, can_go

    def check_current_can_go(self, screen_name: str) -> bool:
        """
        Determine if the current screen can go to the target screen (requires current screen to be identified).

        Args:
            screen_name: Target screen name.

        Returns:
            bool: Whether it can go to the target screen.
        """
        current_screen_name = self.ctx.screen_loader.current_screen_name
        route = self.ctx.screen_loader.get_screen_route(current_screen_name, screen_name)
        return route is not None and route.can_go

    @property
    def previous_node(self) -> NodeStateProxy:
        """
        Get a proxy object for safely accessing the execution state and result of the previous node.

    In the node's execution function, the previous node's information can be accessed via `self.previous_node`,
    which is useful for determining the behavior of the current step based on the previous step's result.

    Returns:
        NodeStateProxy: A proxy containing state and result of the previous node.

    Example:
        @operation_node(Lng.OP_K_C2DDF07BC7)
        def process_node(self) -> OperationRoundResult:
            # Check if the previous node succeeded and its status is 'precondition completed'
            if self.previous_node.is_success and self.previous_node.status == 'precondition completed':
                print(f'From node: {self.previous_node.name}')
                # Use data returned by the previous node
                prev_data = self.previous_node.data
                # ... process ...
            return self.round_success()
        """
        return NodeStateProxy(self._previous_node, self._previous_round_result)

    @property
    def current_node(self) -> NodeStateProxy:
        """
        Get the proxy object of the currently executing node.

        Returns:
            NodeStateProxy: A proxy object containing the current node.
        """
        return NodeStateProxy(self._current_node)

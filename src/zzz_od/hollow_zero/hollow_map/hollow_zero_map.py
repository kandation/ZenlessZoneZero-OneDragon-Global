import time

from typing import List, Optional

from one_dragon.base.geometry.rectangle import Rect
from zzz_od.hollow_zero.game_data.hollow_zero_event import HollowZeroEntry
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log


class HollowZeroMapNode:

    def __init__(self, pos: Rect, entry: HollowZeroEntry,
                 check_time: Optional[float] = None,
                 confidence: float = 0):
        self.pos: Rect = pos
        self.entry: HollowZeroEntry = entry
        self.check_time: float = time.time() if check_time is None else check_time  # See code.
        self.confidence: float = confidence
        self.visited_times: int = 0  # See code.

        # See code.
        self.path_first_node: Optional[HollowZeroMapNode] = None  # See code.
        self.path_first_need_step_node: Optional[HollowZeroMapNode] = None  # See code.
        self.path_last_node: Optional[HollowZeroMapNode] = None  # 2
        self.path_step_cnt: int = -1  # See code.
        self.path_node_cnt: int = -1  # See code.
        self.path_go_way: int = 1  # 0= 1=

    @property
    def gt_max_visited_times(self) -> bool:
        return self.visited_times >= self.entry.can_visited_times

    @property
    def next_node_to_move(self):
        return self.path_first_need_step_node if self.path_go_way == 1 else self.path_first_node


class HollowZeroMap:

    def __init__(self, nodes: List[HollowZeroMapNode],
                 current_idx: int,
                 edges: dict[int, List[int]],
                 check_time: Optional[float] = None):
        self.nodes: List[HollowZeroMapNode] = nodes
        self.current_idx: int = current_idx
        self.edges: dict[int, List[int]] = edges
        self.check_time: float = time.time() if check_time is None else check_time  # See code.

        # See code.
        self.not_current_map_times: int = 0

    @property
    def is_valid_map(self) -> bool:
        """
        判断一个地图是否合法
        判断 [当前] 节点是否存在
        :return:
        """
        return self.current_idx is not None

    def contains_entry(self, entry_name: str) -> bool:
        """
        是否保护某个类型的格子
        :param entry_name:
        :return:
        """
        for node in self.nodes:
            if node.entry.entry_name == entry_name:
                return True

        return False

    def search_entry(self, entry_name: str) -> bool:
        for node in self.nodes:
            if node.entry.entry_name == entry_name:
                log.info(*log_pt('Found node [%(p0)s]', entry_name))
                return True
        return False

    def init_path_related(self) -> None:
        """
        初始化寻路相关信息
        :return:
        """
        for node in self.nodes:
            node.path_first_node = None  # See code.
            node.path_first_need_step_node = None  # See code.
            node.path_last_node = None
            node.path_step_cnt = -1  # See code.
            node.path_node_cnt = -1

            node.path_go_way = 1  # 0= 1=

        if self.is_valid_map:
            current_node = self.nodes[self.current_idx]
            current_node.path_step_cnt = 0
            current_node.path_node_cnt = 0

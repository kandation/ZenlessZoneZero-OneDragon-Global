from cv2.typing import MatLike
from typing import Optional, List

from one_dragon.base.geometry.point import Point
from one_dragon.utils import cal_utils
from zzz_od.hollow_zero.hollow_map.hollow_map_utils import is_same_node
from zzz_od.hollow_zero.hollow_map.hollow_zero_map import HollowZeroMapNode, HollowZeroMap


def search_map(current_map: HollowZeroMap, avoid_entry_list: set[str], visited_nodes: List[HollowZeroMapNode]) -> None:
    """
    :param current_map: 
    :param: avoid_entry_list: 
    :param: visited_nodes:  
    :return:
    """
    if current_map is None:
        return

    current_map.init_path_related()
    if not current_map.is_valid_map:
        return

    # See code.
    result_1 = _bfs_search_map(current_map, [current_map.current_idx], avoid_entry_list, visited_nodes)

    # []
    # See code.
    start_idx_list = []
    for idx in range(len(current_map.nodes)):
        node = current_map.nodes[idx]
        if node.path_step_cnt >= 0:
            start_idx_list.append(idx)

    result_2 = _bfs_search_map(current_map, start_idx_list, None, visited_nodes)

    return result_2


def _bfs_search_map(
        current_map: HollowZeroMap,
        start_idx_list: List[int],
        avoid_entry_list: Optional[set[str]] = None,
        visited_nodes: List[HollowZeroMapNode] = None
) -> None:
    """
    Use BFS to find the shortest path to each node on the map
    :param current_map: Recognized map information
    :param start_idx_list: Starting node index list: in the first search, only the current node; in the second search, it will include the path results from the first search
    :param avoid_entry_list: Avoided waypoints
    :param visited_nodes: Nodes that have been visited; these do not require steps when passing again later
    :return:
    """
    bfs_queue: List[int] = []  # See code.
    searched: set[int] = set()  # See code.
    for idx in start_idx_list:
        bfs_queue.append(idx)
        searched.add(idx)

    # ；
    while len(bfs_queue) > 0:
        next_bfs_queue: List[int] = []  # See code.
        bfs_idx = 0  # See code.
        while bfs_idx < len(bfs_queue):  # bfs_queue while
            current_idx = bfs_queue[bfs_idx]
            current_node = current_map.nodes[current_idx]
            searched.add(current_idx)
            bfs_idx += 1  # See code.

            if current_idx not in current_map.edges:  # See code.
                continue

            for next_idx in current_map.edges[current_idx]:  # See code.
                if next_idx in searched:  # See code.
                    continue

                next_node = current_map.nodes[next_idx]
                next_entry = next_node.entry

                if not next_entry.can_go:  # See code.
                    continue
                if avoid_entry_list is not None and next_entry.entry_name in avoid_entry_list:  # See code.
                    continue

                need_step = next_entry.need_step  # See code.

                # See code.
                # See code.
                # See code.
                # https://github.com/OneDragon-Anything/ZenlessZoneZero-OneDragon/issues/382
                # hollow_runner ，
                # if (next_entry.entry_name == ''  #
                #         and visited_nodes is not None
                # and had_been_visited(next_node, visited_nodes)):  #
                #     need_step = 0

                # See code.
                next_step_cnt = current_node.path_step_cnt + need_step
                # See code.
                if next_step_cnt <= 1 and next_entry.need_step > 0:
                    first_need_step_node = next_node
                else:
                    first_need_step_node = current_node.path_first_need_step_node

                # See code.
                next_node.path_first_node = next_node if current_node.path_first_node is None else current_node.path_first_node
                next_node.path_first_need_step_node = first_need_step_node
                next_node.path_last_node = current_node
                next_node.path_step_cnt = next_step_cnt
                next_node.path_node_cnt = current_node.path_node_cnt + 1
                # See code.

                if next_step_cnt == current_node.path_step_cnt:  # See code.
                    if next_idx in bfs_queue:  # See code.
                        pass
                    elif next_idx in next_bfs_queue:  # See code.
                        next_bfs_queue.remove(next_idx)
                        bfs_queue.append(next_idx)
                    else:  # See code.
                        bfs_queue.append(next_idx)
                else:  # See code.
                    if next_idx not in next_bfs_queue:
                        next_bfs_queue.append(next_idx)

        bfs_queue = next_bfs_queue


def get_route_in_1_step(current_map: HollowZeroMap,
                        visited_nodes: List[HollowZeroMapNode],
                        target_entry_list: Optional[List[str]] = None) -> Optional[HollowZeroMapNode]:
    """
    1
    :param current_map: 
    :param visited_nodes:  
    :param target_entry_list:  
    :return:
    """
    target: Optional[HollowZeroMapNode] = None
    for node in current_map.nodes:
        if node.path_step_cnt != 1:  # 1
            continue

        entry = node.entry  # See code.
        if target_entry_list is not None and entry.entry_name not in target_entry_list:  # See code.
            continue

        if had_been_visited(node, visited_nodes):  # See code.
            continue

        if target is None or target.path_node_cnt > node.path_node_cnt:  # See code.
            target = node

    return target


def get_route_by_entry(current_map: HollowZeroMap,
                       entry_name: str,
                       visited_nodes: List[HollowZeroMapNode]) -> Optional[HollowZeroMapNode]:
    """
    :param current_map: 
    :param entry_name: 
    :param visited_nodes: 
    :return:
    """
    target: Optional[HollowZeroMapNode] = None
    for node in current_map.nodes:
        if node.path_step_cnt == -1:  # See code.
            continue
        entry = node.entry
        if entry is None or entry.entry_name != entry_name:
            continue

        if had_been_visited(node, visited_nodes):
            continue

        # See code.
        # See code.
        if (target is None
                or target.path_step_cnt > node.path_step_cnt
                or (target.path_step_cnt == node.path_step_cnt and target.path_node_cnt > node.path_node_cnt)):
            target = node

    return target


def get_route_by_direction(current_map: HollowZeroMap, direction: str) -> Optional[HollowZeroMapNode]:
    """
    :param current_map: 
    :param direction: 
    :return:
    """
    target: Optional[HollowZeroMapNode] = None
    for node in current_map.nodes:
        if node.path_step_cnt == -1:  # See code.
            continue
        if node.entry.entry_name in ['当前', '空白已通行', '空白未通行']:
            continue

        # See code.
        if target is None:
            target = node
        elif direction == 'w' and target.pos.y1 > node.pos.y1:
            target = node
        elif direction == 's' and target.pos.y2 < node.pos.y2:
            target = node
        elif direction == 'a' and target.pos.x1 > node.pos.x1:
            target = node
        elif direction == 'd' and target.pos.x2 < node.pos.x2:
            target = node

    return target


def had_been_visited(current: HollowZeroMapNode, visited_nodes: List[HollowZeroMapNode]) -> bool:
    """
    Determine whether a node has already been attempted to go to
    Some nodes allow multiple attempts to go (e.g., performance inspection points) to avoid missing due to various strange situations
    """
    for visited in visited_nodes:
        if visited.gt_max_visited_times and is_same_node(current, visited):
            return True
    return False


def draw_map(screen: MatLike, current_map: HollowZeroMap,
             next_node: Optional[HollowZeroMapNode] = None, to_click: Optional[Point] = None) -> MatLike:
    """
    :param screen:
    :param current_map:
    :return:
    """
    import cv2
    to_draw = screen.copy()

    for node in current_map.nodes:
        cv2.rectangle(to_draw, (node.pos.x1, node.pos.y1), (node.pos.x2, node.pos.y2), (255, 0, 0), 2)

    for i, j_list in current_map.edges.items():
        for j in j_list:
            if j > i:
                node_1 = current_map.nodes[i]
                node_2 = current_map.nodes[j]
                cv2.line(to_draw, node_1.pos.center.tuple(), node_2.pos.center.tuple(),
                         (0, 255, 0), 2)

    for node in current_map.nodes:
        # idx
        msg = f'{node.entry.entry_id} : {node.path_step_cnt}'
        cv2.putText(to_draw, msg, (node.pos.left_top + Point(0, 20)).tuple(), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (0, 0, 255), 2)

    if next_node is not None:
        cv2.circle(to_draw, next_node.pos.center.tuple(), 20, (0, 0, 255), 2)
    if to_click is not None:
        cv2.circle(to_draw,to_click.tuple(), 10, (0, 0, 255), 2)

    return to_draw

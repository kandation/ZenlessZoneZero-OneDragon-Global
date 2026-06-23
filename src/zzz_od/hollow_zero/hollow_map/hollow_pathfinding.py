from cv2.typing import MatLike
from typing import Optional, List

from one_dragon.base.geometry.point import Point
from one_dragon.utils import cal_utils
from zzz_od.hollow_zero.hollow_map.hollow_map_utils import is_same_node
from zzz_od.hollow_zero.hollow_map.hollow_zero_map import HollowZeroMapNode, HollowZeroMap


def search_map(current_map: HollowZeroMap, avoid_entry_list: set[str], visited_nodes: List[HollowZeroMapNode]) -> None:
    """
    对当前地图进行搜索 获取前往每个节点的路径
    :param current_map: 识别到的地图信息
    :param: avoid_entry_list: 避免途经点
    :param: visited_nodes: 已经去过的节点 这些在后续再经过时不需要步数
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
    使用宽度搜索 找到达地图上每一个节点的最短路径
    :param current_map: 识别到的地图信息
    :param start_idx_list: 起始的节点下标列表：在第1次搜索时，只有当前节点；第2次搜索时，会包含第1次搜索的路径结果
    :param avoid_entry_list: 避免途经点
    :param: visited_nodes: 已经去过的节点 这些在后续再经过时不需要步数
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
    获取1步能到的节点的路径
    :param current_map: 当前的地图
    :param visited_nodes: 已经去过的节点 就不会再去了
    :param target_entry_list: 传入时 只考虑前往这些限定格子类型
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
    找一条最短的 能到达目标类型格子的 路径
    :param current_map: 当前的地图
    :param entry_name: 需要前往的格子类型
    :param visited_nodes: 已经尝试去过的格子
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
    找一条最远的 符合目标方向的 路径
    主要用于兜底情况 按副本类型找一个方向前进
    :param current_map: 当前地图
    :param direction: 方向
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
    判断节点是否已经尝试前往过了
    部分节点允许多次尝试前往 (例如 业绩考察点) 避免各种奇怪的情况错过
    """
    for visited in visited_nodes:
        if visited.gt_max_visited_times and is_same_node(current, visited):
            return True
    return False


def draw_map(screen: MatLike, current_map: HollowZeroMap,
             next_node: Optional[HollowZeroMapNode] = None, to_click: Optional[Point] = None) -> MatLike:
    """
    在图上画出地图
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

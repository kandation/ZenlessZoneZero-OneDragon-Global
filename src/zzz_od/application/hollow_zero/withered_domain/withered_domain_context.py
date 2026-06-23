from __future__ import annotations

import random
from concurrent.futures import Future, ThreadPoolExecutor
from typing import TYPE_CHECKING, List, Optional

from cv2.typing import MatLike

from one_dragon.base.geometry.point import Point
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.operation.application import application_const
from one_dragon.utils import cv2_utils, str_utils
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from zzz_od.application.hollow_zero.withered_domain import withered_domain_const
from zzz_od.application.hollow_zero.withered_domain.withered_domain_config import (
    WitheredDomainConfig,
)
from zzz_od.game_data.agent import Agent, AgentEnum
from zzz_od.hollow_zero.game_data.hollow_zero_event import HollowZeroEntry
from zzz_od.hollow_zero.hollow_level_info import HollowLevelInfo
from zzz_od.hollow_zero.hollow_map import hollow_map_utils, hollow_pathfinding
from zzz_od.hollow_zero.hollow_map.hollow_zero_map import (
    HollowZeroMap,
    HollowZeroMapNode,
)
from zzz_od.hollow_zero.hollow_map.hollow_zero_map_service import HollowZeroMapService
from zzz_od.hollow_zero.hollow_zero_challenge_config import (
    HollowZeroChallengeConfig,
    HollowZeroChallengePathFinding,
)
from zzz_od.hollow_zero.hollow_zero_data_service import HallowZeroDataService

if TYPE_CHECKING:
    from zzz_od.context.zzz_context import ZContext

_withered_domain_context_executor = ThreadPoolExecutor(thread_name_prefix='withered_domain_context_executor', max_workers=16)


class WitheredDomainContext:

    def __init__(self, ctx: ZContext):
        self.ctx: ZContext = ctx

        self.challenge_config: Optional[HollowZeroChallengeConfig] = None

        self.agent_list: Optional[List[Agent]] = None

        self.data_service: HallowZeroDataService = HallowZeroDataService()
        self.level_info: HollowLevelInfo = HollowLevelInfo()

        self.map_service: HollowZeroMapService = HollowZeroMapService(ctx, self.data_service)

        self.map_results: List[HollowZeroMap] = []  # See code.
        self._visited_nodes: List[HollowZeroMapNode] = []  # See code.
        self.last_target_node: Optional[HollowZeroMapNode] = None  # See code.
        self._last_current_node: Optional[HollowZeroMapNode] = None  # See code.
        self.speed_up_clicked: bool = False  # See code.
        self.invalid_map_times: int = 0  # See code.

    def init_before_run(self) -> None:
        """
        应用开始前的初始化
        """
        self.data_service.reload()
        config: WitheredDomainConfig = self.ctx.run_context.get_config(
            app_id=withered_domain_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        if config is None or config.challenge_config is None:
            self.challenge_config = HollowZeroChallengeConfig('', is_mock=True)
        else:
            self.challenge_config = HollowZeroChallengeConfig(config.challenge_config)

    def _match_agent_in(self, img: MatLike, possible_agents: Optional[List[Agent]] = None) -> Optional[Agent]:
        """
        在候选列表中匹配角色
        :return:
        """
        prefix = 'avatar_'
        if possible_agents is None:
            possible_agents = [agent_enum.value for agent_enum in AgentEnum]
        for agent in possible_agents:
            if agent is None:
                continue
            for template_id in agent.template_id_list:
                mrl = self.ctx.tm.match_template(img, 'hollow', prefix + template_id, threshold=0.8)
                if mrl.max is not None:
                    return agent

        return None

    def get_next_to_move(self, current_map: HollowZeroMap) -> Optional[HollowZeroMapNode]:
        """
        获取下一步的需要点击的节点
        :param current_map:
        :return:
        """
        if not current_map.is_valid_map:  # [][]
            self.invalid_map_times += 1
            if self.invalid_map_times >= 5:  # See code.
                # []
                for node in current_map.nodes:
                    if node.entry.entry_name == '空白已通行':
                        node.path_last_node = node
                        node.path_first_node = node
                        node.path_first_need_step_node = node
                        node.path_step_cnt = 999
                        node.path_node_cnt = 1
                        log.info(*log_nt('Priority [Blank passed]'))
                        self.invalid_map_times = 0
                        return node
            # []
            return None
        else:
            self.invalid_map_times = 0

        hollow_pathfinding.search_map(current_map, set(self._get_avoid()), self._visited_nodes)

        # See code.
        target = hollow_pathfinding.get_route_in_1_step(current_map, self._visited_nodes,
                                                       target_entry_list=self._get_go_in_1_step())
        target = self.try_target_node(current_map, target)
        if target is not None:
            log.info(*log_nt('Priority [One-step]'))
            return target

        go_priority_list = self._get_waypoint()

        for to_go in go_priority_list:
            target = hollow_pathfinding.get_route_by_entry(current_map, to_go, self._visited_nodes)
            target = self.try_target_node(current_map, target)
            if target is None:
                continue
            log.info(*log_nt('Priority [Waypoint]'))
            return target

        # See code.
        must_go_list = [
            '守门人',
            '传送点',
            '不宜久留'
        ]

        for to_go in must_go_list:
            target = hollow_pathfinding.get_route_by_entry(current_map, to_go, self._visited_nodes)
            target = self.try_target_node(current_map, target)
            if target is not None:
                log.info(*log_nt('Priority [Destination]'))
                return target

            # ，
            target = hollow_pathfinding.get_route_by_entry(current_map, to_go, [])
            target = self.try_target_node(current_map, target)
            if target is not None:
                log.info(*log_nt('Priority [Destination]'))
                target.path_go_way = 0
                return target

        # See code.
        target = hollow_pathfinding.get_route_in_1_step(current_map, self._visited_nodes,
                                                        target_entry_list=self.data_service.get_no_battle_list())
        target = self.try_target_node(current_map, target)
        if target is not None:
            log.info(*log_nt('Priority [Random Step]'))
            return target

        # See code.
        direction = 'w'
        if self.level_info.level >= 2 and self.level_info.phase == 1:
            direction = 'w'
        elif self.level_info.mission_type_name == '施工废墟':
            direction = 'd'
        elif self.level_info.mission_type_name == '巨厦遗骸':
            direction = 'd'

        target = hollow_pathfinding.get_route_by_direction(current_map, direction)
        target = self.try_target_node(current_map, target)
        if target is not None:
            log.info(*log_nt('Priority [Direction]'))
            return target

        # See code.
        target = hollow_pathfinding.get_route_in_1_step(current_map, self._visited_nodes)
        target = self.try_target_node(current_map, target)
        if target is not None:
            log.info(*log_nt('Priority [Fallback]'))
            return target

        # []
        if current_map.current_idx is not None:
            current_node = current_map.nodes[current_map.current_idx]
            if hollow_map_utils.is_same_node(self._last_current_node, current_node):
                arr = ['w', 's', 'a', 'd']
                arr.remove(direction)
                direction = arr[random.randint(0, len(arr) - 1)]
            self._last_current_node = current_node

            # See code.
            if direction == 'w':
                to_go = current_node.pos.center - Point(0, current_node.pos.height)
            elif direction == 's':
                to_go = current_node.pos.center + Point(0, current_node.pos.height)
            elif direction == 'a':
                to_go = current_node.pos.center - Point(current_node.pos.width, 0)
            else:
                to_go = current_node.pos.center + Point(current_node.pos.width, 0)

            fake_node = HollowZeroMapNode(
                pos=Rect(to_go.x, to_go.y, to_go.x, to_go.y),
                entry=HollowZeroEntry('0000-fake'),
            )
            fake_node.path_first_node = fake_node
            fake_node.path_first_need_step_node = fake_node
            fake_node.path_step_cnt = 999
            fake_node.path_node_cnt = 1
            log.info(*log_nt('Priority [Random Adjacent]'))
            return fake_node

    def try_target_node(self, current_map: HollowZeroMap, target: HollowZeroMapNode) -> Optional[HollowZeroMapNode]:
        """
        找到目标点后 针对一些可能识别错误的场景进行修正
        判断是否需要前往
        @param current_map: 当前地图
        @param target: 目标点
        @return: 需要前往的目标点
        """
        if target is None:
            return None
        # See code.
        if (self.last_target_node is not None
                and hollow_map_utils.is_same_node(self.last_target_node, target)):
            # See code.
            last_node_to_move = self.last_target_node.next_node_to_move
            curr_node_to_move = target.next_node_to_move
            if hollow_map_utils.is_same_node(last_node_to_move, curr_node_to_move):
                # See code.
                target.path_go_way = 0
                if (
                        target.entry.entry_name in ['零号银行', '业绩考察点']  # See code.
                        and curr_node_to_move.entry.entry_name in ['门扉禁闭-财富', '门扉禁闭-善战', '门扉禁闭-侵蚀']  # See code.
                ):
                    # See code.
                    self.update_context_after_move(current_map, target, update_current=False)
                    return None

        self.last_target_node = target
        return target

    def update_context_after_move(self, current_map: HollowZeroMap, node: HollowZeroMapNode,
                                  update_current: bool = True) -> None:
        """
        点击后 更新
        :param current_map: 当前地图
        :param node: 前往的节点
        :param update_current: 是否更新当前地图
        :return:
        """
        visited = None
        for v in self._visited_nodes:
            if hollow_map_utils.is_same_node(node, v):
                visited = v
                break

        if visited is not None:
            visited.visited_times += 1
        else:
            # nodemap  []
            # See code.
            visited = HollowZeroMapNode(node.pos, node.entry)
            visited.visited_times = 1
            self._visited_nodes.append(visited)

        # See code.
        if update_current:
            self.update_map_current_node(current_map, node)

        # node visited
        if visited.entry.is_tp:
            self._visited_nodes.clear()

            if visited.entry.entry_name == '传送点':
                if self.level_info is not None:
                    self.level_info.to_next_phase()
                self.map_service.clear_map_result()

    def update_map_current_node(self, current_map: HollowZeroMap, node: HollowZeroMapNode) -> None:
        """
        更新地图的当前节点
        :param current_map: 地图
        :param node: 当前点击前往的节点
        :return:
        """
        next_current_node: HollowZeroMapNode = node
        if node.entry.entry_name == '门扉禁闭-善战':  # See code.
            next_current_node = node.path_last_node
        elif node.entry.entry_name in ['轨道-上', '轨道-下', '轨道-左', '轨道-右']:  # See code.
            idx = hollow_map_utils.get_node_index(current_map, node)  # See code.
            if idx is not None and idx in current_map.edges and len(current_map.edges[idx]) > 0:
                # See code.
                next_current_node = current_map.nodes[current_map.edges[idx][0]]

        next_current_node_idx: int = -1
        for i in range(len(current_map.nodes)):
            if hollow_map_utils.is_same_node(current_map.nodes[i], next_current_node):
                next_current_node_idx = i
                break

        if next_current_node_idx == -1:
            return

        # []
        if current_map.current_idx is not None:
            # []
            current_node = current_map.nodes[current_map.current_idx]
            current_node.entry = self.data_service.name_2_entry['空白已通行']
            # See code.
            current_node.confidence = 0.6

        # []
        next_current_node.entry = self.data_service.name_2_entry['当前']
        next_current_node.confidence = 0.6
        current_map.current_idx = next_current_node_idx

    def update_to_next_level(self) -> None:
        """
        前往下一层了 更新信息
        """
        self._visited_nodes.clear()
        if self.level_info is not None:
            self.level_info.to_next_level()
        self.last_target_node = None
        self.map_service.clear_map_result()

    def init_level_info(self, mission_type_name: str, mission_name: str,
                        level: int = 1, phase: int = 1) -> None:
        """
        重新开始空洞时 初始化空洞的信息
        """
        self.level_info = HollowLevelInfo(mission_type_name, mission_name, level, phase)

    def update_agent_list_after_support(self, new_agent: Agent, pos: int) -> None:
        """
        呼叫支援后 更新角色列表
        :param new_agent: 加入的代理人
        :param pos: 位置 1~3
        :return:
        """
        if self.agent_list is None:
            return
        idx = pos - 1
        if idx < 0 or idx >= len(self.agent_list):
            return
        if self.agent_list[idx] is None:  # See code.
            self.agent_list[idx] = new_agent
        else:
            none_idx: int = -1
            for i in range(len(self.agent_list)):
                if self.agent_list[i] is None:
                    none_idx = i
                    break

            if none_idx == -1:  # See code.
                self.agent_list[idx] = new_agent
            else:  # See code.
                self.agent_list[none_idx] = self.agent_list[idx]
                self.agent_list[idx] = new_agent

    def had_been_entry(self, entry_name: str) -> bool:
        """
        是否曾经到达过某种类型的格子
        :param entry_name:
        :return:
        """
        for visited in self._visited_nodes:
            if visited.entry.entry_name == entry_name and visited.gt_max_visited_times:
                return True
        return False

    def _get_go_in_1_step(self) -> List[str]:
        """
        一步可达时前往
        :return:
        """
        if self.challenge_config.path_finding == HollowZeroChallengePathFinding.DEFAULT.value.value:
            return self.data_service.get_default_go_in_1_step_entry_list()
        elif self.challenge_config.path_finding == HollowZeroChallengePathFinding.ONLY_BOSS.value.value:
            return self.data_service.get_only_boss_go_in_1_step_entry_list()
        elif self.challenge_config.path_finding == HollowZeroChallengePathFinding.CUSTOM.value.value:
            return self.challenge_config.go_in_1_step
        else:
            return []

    def _get_waypoint(self) -> List[str]:
        """
        途经点
        :return:
        """
        if self.challenge_config.path_finding == HollowZeroChallengePathFinding.DEFAULT.value.value:
            return self.data_service.get_default_waypoint_entry_list()
        elif self.challenge_config.path_finding == HollowZeroChallengePathFinding.ONLY_BOSS.value.value:
            return self.data_service.get_only_boss_waypoint_entry_list()
        elif self.challenge_config.path_finding == HollowZeroChallengePathFinding.CUSTOM.value.value:
            return self.challenge_config.waypoint
        else:
            return []

    def _get_avoid(self) -> List[str]:
        """
        避免途经点
        :return:
        """
        if self.challenge_config.path_finding == HollowZeroChallengePathFinding.DEFAULT.value.value:
            return self.data_service.get_default_avoid_entry_list()
        elif self.challenge_config.path_finding == HollowZeroChallengePathFinding.ONLY_BOSS.value.value:
            return self.data_service.get_default_avoid_entry_list()
        elif self.challenge_config.path_finding == HollowZeroChallengePathFinding.CUSTOM.value.value:
            return self.challenge_config.avoid
        else:
            return []

    def check_info_before_move(self, screen: MatLike, current_map: HollowZeroMap):
        self.check_agent_list(screen, skip_if_checked=True)  # See code.
        self._check_mission_level(screen, current_map)

    def _check_mission_level(self, screen: MatLike, current_map: HollowZeroMap) -> None:
        """
        如果之前没有初始化好副本信息 靠当前画面识别 断点继续时有用
        :param screen:
        :param current_map: 当前地图信息
        :return:
        """
        level_info = self.level_info
        if level_info.level == -1:  # See code.
            area = self.ctx.screen_loader.get_area('零号空洞-事件', '当前层数')
            part = cv2_utils.crop_image_only(screen, area.rect)
            ocr_result = self.ctx.ocr.run_ocr_single_line(part)
            digit = str_utils.get_positive_digits(ocr_result, err=-1)
            level_info.level = digit

        if level_info.phase == -1:  # See code.
            if level_info.level in [2, 3]:  # 2 3
                if current_map.contains_entry('传送点'):
                    level_info.phase = 1
                else:
                    level_info.phase = 2
            else:  # 11
                level_info.phase = 1

        # See code.
        if level_info.mission_type_name is None:
            if level_info.level in [2, 3] and level_info.phase == 1:
                if current_map.contains_entry('假面研究者'):
                    level_info.mission_type_name = '旧都列车'

        # See code.
        if level_info.mission_type_name is None:
            if current_map.contains_entry('投机客') or current_map.contains_entry('门扉禁闭-财富'):
                level_info.mission_type_name = '施工废墟'

    def check_agent_list(self, screen: MatLike, skip_if_checked: bool = False) -> Optional[List[Agent]]:
        """
        识别空洞画面里的角色列表
        """
        if skip_if_checked and self.agent_list is not None:
            return self.agent_list

        check: bool = False
        if self.agent_list is not None:
            check = self._check_agent_list_in_parallel(screen, self.agent_list)
        if not check:  # See code.
            self._check_agent_list_in_parallel(screen, None)

        return self.agent_list

    def _check_agent_list_in_parallel(self, screen: MatLike, possible_agents: Optional[List[Agent]] = None) -> bool:
        check_agent_area = [
            self.ctx.screen_loader.get_area('零号空洞-事件', ('角色-%d' % i))
            for i in range(1, 4)
        ]
        area_img = [
            cv2_utils.crop_image_only(screen, i.rect)
            for i in check_agent_area
        ]

        result_agent_list: List[Optional[Agent]] = []
        future_list: List[Future] = []

        for i in range(len(area_img)):
            img = area_img[i]
            rect = check_agent_area[i].rect
            future_list.append(_withered_domain_context_executor.submit(self._match_agent_in, img, possible_agents))

        any_not_none: bool = False
        for future in future_list:
            try:
                result = future.result()
                result_agent_list.append(result)
                if result is not None:
                    any_not_none = True
            except Exception:
                log.error(*log_nt('Recognize character avatar failed'), exc_info=True)
                result_agent_list.append(None)

        if any_not_none:  # ok
            self.agent_list = result_agent_list
            return True
        else:
            return False

    def init_before_hollow_start(self, mission_type_name: str, mission_name: str,
                                 level: int = 1, phase: int = 1) -> None:
        """
        进入空洞时 进行对应的初始化
        :return:
        """
        self.map_service.init_event_yolo()
        self.init_level_info(mission_type_name, mission_name, level, phase)
        self.agent_list = None

    def after_app_shutdown(self) -> None:
        """
        App关闭后进行的操作 关闭一切可能资源操作
        @return:
        """
        _withered_domain_context_executor.shutdown(wait=False, cancel_futures=True)

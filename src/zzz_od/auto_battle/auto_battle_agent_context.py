from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor, Future
from typing import Optional, List, Union, Tuple, Callable, TYPE_CHECKING

from cv2.typing import MatLike

from one_dragon.base.conditional_operation.state_recorder import StateRecord, StateRecorder
from one_dragon.base.screen.screen_area import ScreenArea
from one_dragon.utils import cv2_utils, cal_utils
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from zzz_od.auto_battle.agent_state import agent_state_checker
from zzz_od.auto_battle.auto_battle_state import BattleStateEnum
from zzz_od.game_data.agent import Agent, AgentEnum, AgentStateCheckWay, CommonAgentStateEnum, AgentStateDef

if TYPE_CHECKING:
    from zzz_od.context.zzz_context import ZContext
    from zzz_od.auto_battle.auto_battle_operator import AutoBattleOperator

_battle_agent_context_executor = ThreadPoolExecutor(thread_name_prefix='od_battle_agent_context', max_workers=16)
_agent_state_check_method: dict[AgentStateCheckWay, Callable] = {
    AgentStateCheckWay.COLOR_RANGE_CONNECT: agent_state_checker.check_cnt_by_color_range,
    AgentStateCheckWay.COLOR_RANGE_EXIST: agent_state_checker.check_exist_by_color_range,
    AgentStateCheckWay.BACKGROUND_GRAY_RANGE_LENGTH: agent_state_checker.check_length_by_background_gray,
    AgentStateCheckWay.FOREGROUND_GRAY_RANGE_LENGTH: agent_state_checker.check_length_by_foreground_gray,
    AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH: agent_state_checker.check_length_by_foreground_color,
    AgentStateCheckWay.TEMPLATE_NOT_FOUND: agent_state_checker.check_template_not_found,
    AgentStateCheckWay.TEMPLATE_FOUND: agent_state_checker.check_template_found,
    AgentStateCheckWay.COLOR_CHANNEL_MAX_RANGE_EXIST: agent_state_checker.check_exist_by_color_channel_max_range,
    AgentStateCheckWay.COLOR_CHANNEL_EQUAL_RANGE_CONNECT: agent_state_checker.check_cnt_by_color_channel_equal_range,
}


class AgentInfo:

    def __init__(self, agent: Optional[Agent], energy: int = 0,
                 special_ready: bool = False,
                 ultimate_ready: bool = False,
                 matched_template_id: Optional[str] = None):
        self.agent: Agent = agent
        self.matched_template_id: Optional[str] = matched_template_id  # ID
        self.energy: int = energy  # See code.
        self.special_ready: bool = special_ready  # See code.
        self.ultimate_ready: bool = ultimate_ready  # See code.


class TeamInfo:

    def __init__(self, agent_names: Optional[List[str]] = None):
        self.agent_list: List[AgentInfo] = []

        self.should_check_all_agents: bool = agent_names is None  # See code.
        self.check_agent_same_times: int = 0  # See code.
        self.check_agent_diff_times: int = 0  # See code.
        self.update_agent_lock = threading.Lock()
        self.agent_update_time: float = 0  # See code.

        if agent_names is not None:
            for agent_name in agent_names:
                for agent_enum in AgentEnum:
                    if agent_name == agent_enum.value.agent_name:
                        self.agent_list.append(AgentInfo(agent_enum.value))
                        break

    def update_agent_list(self,
                          current_agent_list: List[Tuple[Agent, Optional[str]]],
                          energy_list: List[int],
                          special_list: List[int],
                          ultimate_list: List[int],
                          update_time: float,) -> bool:
        """
        :param current_agent_list: ID
        :param energy_list: 
        :param special_list: 
        :param ultimate_list: 
        :param update_time: 
        :return:
        """
        with self.update_agent_lock:

            if self.should_check_all_agents:
                if self.is_same_agent_list(current_agent_list):
                    self.check_agent_diff_times = 0
                    self.check_agent_same_times += 1

                    if self.check_agent_same_times >= 5:  # 5
                        self.should_check_all_agents = False
                        log.debug(*log_nt('Stop recognizing new characters'))
                else:
                    self.check_agent_diff_times += 1
                    self.check_agent_same_times = 0
            else:
                if not self.is_same_agent_list(current_agent_list):
                    self.check_agent_diff_times += 1
                    self.check_agent_same_times = 0

                    if self.check_agent_diff_times >= 250:  # 0.021 5s
                        self.should_check_all_agents = True
                        log.debug(*log_nt('Re-identify new character'))
                else:
                    self.check_agent_diff_times = 0
                    self.check_agent_same_times += 0

            if not self.should_check_all_agents and not self.is_same_agent_list(current_agent_list):
                # See code.
                # See code.
                return False

            all_none: bool = True
            for agent, _ in current_agent_list:
                if agent is not None:
                    all_none = False
                    break
            # See code.
            if all_none:
                return False

            if update_time < self.agent_update_time:  # See code.
                return False
            self.agent_update_time = update_time

            # log.debug(' %s', [
            #     i.agent.agent_name if i.agent is not None else 'none'
            #     for i in self.agent_list
            # ])

            self.agent_list = []
            for i in range(len(current_agent_list)):
                agent, matched_template_id = current_agent_list[i]
                energy = energy_list[i] if i < len(energy_list) else 0
                special_ready = (special_list[i] if i < len(special_list) else 0) > 0
                ultimate_ready = (ultimate_list[i] if i < len(ultimate_list) else 0) > 0
                self.agent_list.append(AgentInfo(agent, energy, special_ready, ultimate_ready, matched_template_id))

            # log.debug(' %s  %.4f',
            #           [i.agent.agent_name if i.agent is not None else 'none' for i in self.agent_list],
            #           update_time)

            return True

    def is_same_agent_list(self, current_agent_list: List[Tuple[Optional[Agent], Optional[str]]]) -> bool:
        """
        :param current_agent_list:
        :return:
        """
        if self.agent_list is None or current_agent_list is None:
            return False
        if len(self.agent_list) != len(current_agent_list):
            return False
        old_agent_ids = [i.agent.agent_id for i in self.agent_list if i.agent is not None]
        new_agent_ids = [agent.agent_id for agent, _ in current_agent_list if agent is not None]
        if len(old_agent_ids) != len(new_agent_ids):
            return False

        for old_agent_id in old_agent_ids:
            if old_agent_id not in new_agent_ids:
                return False

        return True

    def request_check_all_agents(self) -> None:
        """
        请求下一次识别时重新全量匹配所有角色
        """
        with self.update_agent_lock:
            self.should_check_all_agents = True
            self.check_agent_same_times = 0
            self.check_agent_diff_times = 0

    def switch_next_agent(self, update_time: float) -> bool:
        """
        :param update_time: 
        :return:
        """
        with self.update_agent_lock:
            if update_time < self.agent_update_time:
                return False

            if self.agent_list is None or len(self.agent_list) == 0:
                return False
            self.agent_update_time = update_time

            not_none_agent_list = []
            none_cnt: int = 0
            for i in self.agent_list:
                if i.agent is None:
                    none_cnt += 1
                else:
                    not_none_agent_list.append(i)

            next_agent_list = []
            if len(not_none_agent_list) > 0:
                for i in range(1, len(not_none_agent_list)):
                    next_agent_list.append(not_none_agent_list[i])
                next_agent_list.append(not_none_agent_list[0])

            for i in range(none_cnt):
                next_agent_list.append(AgentInfo(None, 0))

            self.agent_list = next_agent_list

            # log.debug('  %s  %.4f',
            #           [ i.agent.agent_name if i.agent is not None else 'none' for i in self.agent_list],
            #           update_time)

            return True

    def switch_prev_agent(self, update_time: float) -> bool:
        """
        :param update_time: 
        :return:
        """
        with self.update_agent_lock:
            if update_time < self.agent_update_time:
                return False

            if self.agent_list is None or len(self.agent_list) == 0:
                return False
            self.agent_update_time = update_time

            not_none_agent_list = []
            none_cnt: int = 0
            for i in self.agent_list:
                if i.agent is None:
                    none_cnt += 1
                else:
                    not_none_agent_list.append(i)

            next_agent_list = []
            if len(not_none_agent_list) > 0:
                next_agent_list.append(not_none_agent_list[-1])
                for i in range(0, len(not_none_agent_list)-1):
                    next_agent_list.append(not_none_agent_list[i])

            for i in range(none_cnt):
                next_agent_list.append(AgentInfo(None, 0))
            self.agent_list = next_agent_list

            # log.debug('  %s  %.4f',
            #           [ i.agent.agent_name if i.agent is not None else 'none' for i in self.agent_list],
            #           update_time)

            return True

    def get_agent_pos(self, agent: Agent) -> int:
        """
        :return: 1~3 0
        """
        for i in range(len(self.agent_list)):
            if self.agent_list[i].agent is None:
                continue
            if self.agent_list[i].agent.agent_id == agent.agent_id:
                return i + 1
        return 0

    def get_agent_pos_by_name(self, agent_name: str) -> int:
        """
        :return: 1~3 0
        """
        switch_agent = None
        for agent_enum in AgentEnum:
            if agent_enum.value.agent_name == agent_name:
                switch_agent = agent_enum.value
                break
        if switch_agent is None:
            return 0

        return self.get_agent_pos(switch_agent)


class CheckAgentState:

    def __init__(self, state: AgentStateDef, total: Optional[int] = None, pos: Optional[int] = None):
        self.state: AgentStateDef = state
        self.total: int = total
        self.pos: int = pos


class AutoBattleAgentContext:

    def __init__(self, ctx: ZContext):
        self.ctx: ZContext = ctx
        self.team_info: TeamInfo = TeamInfo()

        # 1
        self._check_agent_lock = threading.Lock()

        # See code.
        self.area_agent_3_1: ScreenArea | None = None
        self.area_agent_3_2: ScreenArea | None = None
        self.area_agent_3_3: ScreenArea | None = None
        self.area_agent_2_2: ScreenArea | None = None

        # See code.
        self._check_agent_interval: float = 0.5

        # See code.
        self._last_check_agent_time: float = 0
        self._last_switch_agent_time: float = 0
        self._last_ultimate_time: float = 0  # See code.

    def init_screen_area(self) -> None:
        # See code.
        self.area_agent_3_1: ScreenArea = self.ctx.screen_loader.get_area('战斗画面', '头像-3-1')
        self.area_agent_3_2: ScreenArea = self.ctx.screen_loader.get_area('战斗画面', '头像-3-2')
        self.area_agent_3_3: ScreenArea = self.ctx.screen_loader.get_area('战斗画面', '头像-3-3')
        self.area_agent_2_2: ScreenArea = self.ctx.screen_loader.get_area('战斗画面', '头像-2-2')

    def init_auto_op(
            self,
            auto_op: AutoBattleOperator,
    ) -> None:
        """
        Action when loading the auto-battle operator
        """
        self._check_agent_interval = auto_op.check_agent_interval

    def init_battle_agent_context(
            self,
    ) -> None:
        """
        Initialization before auto battle
        """
        self.team_info: TeamInfo = TeamInfo()
        # See code.
        self._last_check_agent_time: float = 0
        self._last_switch_agent_time: float = 0

    def get_possible_agent_list(self) -> Optional[List[Tuple[Agent, Optional[str]]]]:
        """
        Get candidate agent list for matching
        """
        check_all: bool = False
        if self.team_info.should_check_all_agents:
            check_all = True
        elif self.team_info.agent_list is None or len(self.team_info.agent_list) == 0:
            check_all = True
        else:
            for i in self.team_info.agent_list:
                if i.agent is None:
                    check_all = True
                    break
        if check_all:
            return [(agent_enum.value, None) for agent_enum in AgentEnum]
        else:
            return [(i.agent, i.matched_template_id) for i in self.team_info.agent_list if i.agent is not None]

    def check_agent_related(self, screen: MatLike, screenshot_time: float) -> None:
        """
        Determine agent-related content and send events
        :return:
        """
        if not self._check_agent_lock.acquire(blocking=False):
            return

        try:
            if screenshot_time - self._last_check_agent_time < cal_utils.random_in_range(self._check_agent_interval):
                # See code.
                return
            self._last_check_agent_time = screenshot_time

            screen_agent_list = self._check_agent_in_parallel(screen)
            if self._should_force_check_all_agents(screen_agent_list):
                self.team_info.request_check_all_agents()
                self._last_check_agent_time = 0

            energy_state_list, special_state_list, ultimate_state_list, other_state_list = self._check_all_agent_state(screen, screenshot_time, screen_agent_list)

            update_state_record_list = []
            # See code.
            if self.team_info.update_agent_list(
                    screen_agent_list,
                    [(i.value if i is not None else 0) for i in energy_state_list],
                    [(i.value if i is not None else 0) for i in special_state_list],
                    [(i.value if i is not None else 0) for i in ultimate_state_list],
                    screenshot_time):

                for i in self._get_agent_state_records(screenshot_time):
                    update_state_record_list.append(i)

                # See code.
                for i in other_state_list:
                    update_state_record_list.append(i)

            self.ctx.auto_battle_context.state_record_service.batch_update_states(update_state_record_list)
        except Exception:
            log.error(*log_nt('Recognize screen character failed'), exc_info=True)
        finally:
            self._check_agent_lock.release()

    def _should_force_check_all_agents(self, screen_agent_list: List[Tuple[Agent | None, str | None]]) -> bool:
        """
        当前处于战斗画面，但一个角色都识别不到时，下一次强制重新全量识别。
        这样可以兼容战斗内队伍循环切换的新模式，同时避免常驻全量识别带来的性能压力。
        """
        if self.team_info.should_check_all_agents:
            return False

        for agent, _ in screen_agent_list:
            if agent is not None:
                return False

        log.debug('当前识别不到任何角色，下一次截图强制重新识别所有角色')
        return True

    def _check_agent_in_parallel(self, screen: MatLike) -> List[Tuple[Agent, Optional[str]]]:
        """
        Concurrently identify agents
        :return:
        """
        area_rect = [
            self.area_agent_3_1.rect,
            self.area_agent_3_2.rect,
            self.area_agent_3_3.rect,
            self.area_agent_2_2.rect
        ]
        area_img = [cv2_utils.crop_image_only(screen, rect) for rect in area_rect]

        possible_agents = self.get_possible_agent_list()

        result_agent_list: List[Tuple[Optional[Agent], Optional[str]]] = []
        future_list: List[Optional[Future]] = []
        should_check: List[bool] = [True, False, False, False]

        if not self.team_info.should_check_all_agents:
            if len(self.team_info.agent_list) == 3:
                should_check[1] = True
                should_check[2] = True
            elif len(self.team_info.agent_list) == 2:
                should_check[3] = True
        else:
            for i in range(4):
                should_check[i] = True

        for i in range(4):
            if should_check[i]:
                future_list.append(_battle_agent_context_executor.submit(self._match_agent_in, area_img[i], i == 0, possible_agents))
            else:
                future_list.append(None)

        for future in future_list:
            if future is None:
                result_agent_list.append((None, None))
                continue
            try:
                result_agent, result_template_id = future.result()
                result_agent_list.append((result_agent, result_template_id))
            except Exception:
                log.error(*log_nt('Recognize character avatar failed'), exc_info=True)
                result_agent_list.append((None, None))

        if result_agent_list[1][0] is not None and result_agent_list[2][0] is not None:  # 3
            current_agent_list = result_agent_list[:3]
        elif result_agent_list[3][0] is not None:  # 2
            current_agent_list = [result_agent_list[0], result_agent_list[3]]
        else:  # 1
            current_agent_list = [result_agent_list[0]]

        return current_agent_list

    def _match_agent_in(
        self,
        img: MatLike,
        is_front: bool,
        possible_agents: List[Tuple[Agent, Optional[str]]],
    ) -> Tuple[Optional[Agent], Optional[str]]:
        """
        Args:
            img: 
            is_front: 
            possible_agents: 

        Returns:
        """
        # issue #1695
        best_agent: Agent | None = None
        best_template_id: str | None = None
        best_confidence: float = 0

        prefix = "avatar_1_" if is_front else "avatar_2_"
        # See code.
        # 1. ID
        # 2.
        priority_list: list[list[tuple[Agent, str]]] = [[], []]
        for agent, specific_template_id in possible_agents:
            for t_id in agent.template_id_list:
                if specific_template_id is not None and t_id == specific_template_id:
                    priority_list[0].append((agent, t_id))
                else:
                    priority_list[1].append((agent, t_id))

        # See code.
        for agent_template_list in priority_list:
            for agent, template_id in agent_template_list:
                template_name = prefix + template_id
                mrl = self.ctx.tm.match_template(img, "battle", template_name, threshold=0.8)
                if mrl.max is None:
                    continue
                if mrl.max.confidence < best_confidence:
                    continue

                best_agent = agent
                best_template_id = template_id
                best_confidence = mrl.max.confidence

            if best_agent is not None:
                return best_agent, best_template_id

        return None, None

    def _check_agent_state_in_parallel(self, screen: MatLike, screenshot_time: float, agent_state_list: List[CheckAgentState]) -> List[StateRecord]:
        """
        :param screen: 
        :param screenshot_time: 
        :param agent_state_list: 
        :return:
        """
        future_list: List[Future] = []
        for state in agent_state_list:
            future_list.append(_battle_agent_context_executor.submit(self._check_agent_state, screen, screenshot_time, state))

        result_list: List[Optional[StateRecord]] = []
        for future in future_list:
            try:
                record = future.result()
                if record is not None:
                    result_list.append(record)
            except Exception:
                log.error(*log_nt('Recognize character status failed'), exc_info=True)

        return result_list

    def _check_agent_state(self, screen: MatLike, screenshot_time: float, to_check: CheckAgentState) -> Optional[StateRecord]:
        """
        :param screen:
        :param screenshot_time:
        :param to_check: 
        :return:
        """
        value: int = -1
        state = to_check.state
        check_method = _agent_state_check_method[state.check_way]
        value = check_method(ctx=self.ctx, screen=screen, state_def=state, total=to_check.total, pos=to_check.pos)

        if value > -1 and value >= state.min_value_trigger_state:
            # -，0
            should_clear = False
            if state.state_name in [CommonAgentStateEnum.SWITCH_BAN.value.state_name,
                                    CommonAgentStateEnum.GUARD_BREAK.value.state_name]:
                if value == 0:
                    should_clear = True

            return StateRecord(state.state_name, screenshot_time, value, is_clear=should_clear)

    def _check_all_agent_state(self, screen: MatLike, screenshot_time: float,
                               screen_agent_list: List[Tuple[Agent, Optional[str]]]
                               ) -> Tuple[List[StateRecord], List[StateRecord], List[StateRecord], List[StateRecord]]:
        """
        Identify all required agent states
        - Energy bar
        - Agent-specific state
        - HP reduction
        :param screen: game screen
        :param screenshot_time: screenshot timestamp
        :param screen_agent_list: agent list from current screenshot
        :return: three state records: energy, ultimate, agent state
        """

        if screen_agent_list is None or len(screen_agent_list) == 0:
            return [], [], [], []

        total = len(screen_agent_list)
        to_check_list: List[CheckAgentState] = []

        # 、、
        if total == 3:
            energy_state_list = [
                CommonAgentStateEnum.ENERGY_31.value,
                CommonAgentStateEnum.ENERGY_32.value,
                CommonAgentStateEnum.ENERGY_33.value,
            ]
            special_state_list = [
                CommonAgentStateEnum.SPECIAL_31.value,
                CommonAgentStateEnum.SPECIAL_32.value,
                CommonAgentStateEnum.SPECIAL_33.value,
            ]
            ultimate_state_list = [
                CommonAgentStateEnum.ULTIMATE_31.value,
                CommonAgentStateEnum.ULTIMATE_32.value,
                CommonAgentStateEnum.ULTIMATE_33.value,
            ]
        elif len(screen_agent_list) == 2:
            energy_state_list = [
                CommonAgentStateEnum.ENERGY_21.value,
                CommonAgentStateEnum.ENERGY_22.value,
            ]
            special_state_list = [
                CommonAgentStateEnum.SPECIAL_21.value,
                CommonAgentStateEnum.SPECIAL_22.value,
            ]
            ultimate_state_list = [
                CommonAgentStateEnum.ULTIMATE_21.value,
                CommonAgentStateEnum.ULTIMATE_22.value,
            ]
        else:
            energy_state_list = [CommonAgentStateEnum.ENERGY_21.value]
            special_state_list = [CommonAgentStateEnum.SPECIAL_31.value]
            ultimate_state_list = [CommonAgentStateEnum.ULTIMATE_31.value]

        for energy_state in energy_state_list:
            to_check_list.append(CheckAgentState(energy_state))

        for special_state in special_state_list:
            to_check_list.append(CheckAgentState(special_state))

        for ultimate_state in ultimate_state_list:
            to_check_list.append(CheckAgentState(ultimate_state))

        # See code.
        for idx in range(total):
            agent, _ = screen_agent_list[idx]
            if agent is None:
                continue
            if agent.state_list is None or len(agent.state_list) == 0:
                continue
            for state in agent.state_list:
                to_check_list.append(CheckAgentState(state, total, idx + 1))

        # See code.
        to_check_list.append(CheckAgentState(CommonAgentStateEnum.GUARD_BREAK.value))
        # -
        to_check_list.append(CheckAgentState(CommonAgentStateEnum.SWITCH_BAN.value))

        # See code.
        if len(screen_agent_list) == 3:
            state = CommonAgentStateEnum.LIFE_DEDUCTION_31.value
        else:
            state = CommonAgentStateEnum.LIFE_DEDUCTION_21.value
        to_check_list.append(CheckAgentState(state))

        all_state_result_list = self._check_agent_state_in_parallel(screen, screenshot_time, to_check_list)
        energy_len = len(energy_state_list)
        special_len = len(special_state_list)
        ultimate_len = len(ultimate_state_list)

        energy_result_list = all_state_result_list[:energy_len]
        special_result_list = all_state_result_list[energy_len:energy_len + special_len]
        ultimate_result_list = all_state_result_list[energy_len + special_len:energy_len + special_len + ultimate_len]
        other_result_list = all_state_result_list[energy_len + special_len + ultimate_len:]

        return energy_result_list, special_result_list, ultimate_result_list, other_result_list

    def switch_next_agent(self, update_time: float, update_state: bool = True, check_agent: bool = False) -> List[StateRecord]:
        """
        Switch to the next agent in the agent list
        :param update_time: update time
        :param update_state: whether to update state
        :param check_agent: whether the next screenshot needs to identify the agent. In normal switching scenarios, the wrong agent might be switched (the target agent hasn't left the field yet and cannot be switched back), so the screenshot needs to be identified as quickly as possible to correct the agent.
        """
        if self.team_info.switch_next_agent(update_time):
            if check_agent:
                self._last_check_agent_time = 0
            records = self._get_agent_state_records(update_time, switch=True)
            if update_state:
                self.ctx.auto_battle_context.state_record_service.batch_update_states(records)
            return records
        return []

    def switch_prev_agent(self, update_time: float, update_state: bool = True, check_agent: bool = False) -> List[StateRecord]:
        """
        Switch to the previous agent in the agent list
        :param update_time: update time
        :param update_state: whether to update state
        :param check_agent: whether the next screenshot needs to identify the agent. In normal switching scenarios, the wrong agent might be switched (the target agent hasn't left the field yet and cannot be switched back), so the screenshot needs to be identified as quickly as possible to correct the agent.
        """
        if self.team_info.switch_prev_agent(update_time):
            if check_agent:
                self._last_check_agent_time = 0
            records = self._get_agent_state_records(update_time, switch=True)
            if update_state:
                self.ctx.auto_battle_context.state_record_service.batch_update_states(records)
            return records
        return []

    def switch_quick_assist(self, update_time: float, update_state: bool = True) -> Tuple[int, List[StateRecord]]:
        """
        :param update_time: 
        :param update_state: 
        :return:
        """
        # See code.
        switch_agent: Optional[Agent] = None
        latest_recorder: Optional[StateRecorder] = None
        for agent_enum in AgentEnum:
            agent = agent_enum.value
            state_name = f'快速支援-{agent.agent_name}'
            state_recorder = self.ctx.auto_battle_context.state_record_service.get_state_recorder(state_name)
            if state_recorder is None or state_recorder.last_record_time <= 0:
                continue

            if latest_recorder is None or state_recorder.last_record_time > latest_recorder.last_record_time:
                latest_recorder = state_recorder
                switch_agent = agent

        if switch_agent is None:
            return 0, []

        target_agent_pos = self.team_info.get_agent_pos(switch_agent)
        if target_agent_pos == 2:  # See code.
            return target_agent_pos, self.switch_next_agent(update_time, update_state=update_state)
        elif target_agent_pos == 3:  # See code.
            return target_agent_pos, self.switch_prev_agent(update_time, update_state=update_state)
        else:
            return 0, []

    def chain_left(self, update_time: float, update_state: bool = True) -> List[StateRecord]:
        """
        -
        :return:
        """
        # See code.
        chain_name_list = self.get_chain_name()

        # See code.
        if len(chain_name_list) < 1:
            return self.switch_prev_agent(update_time, update_state=update_state)

        if chain_name_list[0] == '邦布':
            agent_name = chain_name_list[1]
        else:
            agent_name = chain_name_list[0]

        # See code.
        states = self._force_reconstruct_agent_states(agent_name, update_time)

        if update_state:
            self.ctx.auto_battle_context.state_record_service.batch_update_states(states)

        return states

    def chain_right(self, update_time: float, update_state: bool = True) -> List[StateRecord]:
        """
        -
        :return:
        """
        # See code.
        chain_name_list = self.get_chain_name()

        # See code.
        if len(chain_name_list) < 2:
            return self.switch_next_agent(update_time, update_state=update_state)

        if chain_name_list[1] == '邦布':
            agent_name = chain_name_list[0]
        else:
            agent_name = chain_name_list[1]

        # See code.
        states = self._force_reconstruct_agent_states(agent_name, update_time)

        if update_state:
            self.ctx.auto_battle_context.state_record_service.batch_update_states(states)

        return states

    def get_chain_name(self) -> List[str]:
        """
        Get the chain attack name
        :return:
        """
        result = []
        all_name_list = ['邦布'] + [agent_enum.value.agent_name for agent_enum in AgentEnum]
        for i in range(1, 3):
            target_name: Optional[str] = None
            latest_recorder: Optional[StateRecorder] = None
            for name in all_name_list:
                state_name = f'连携技-{i}-{name}'
                state_recorder = self.ctx.auto_battle_context.state_record_service.get_state_recorder(state_name)
                if state_recorder is None or state_recorder.last_record_time <= 0:
                    continue

                if latest_recorder is None or state_recorder.last_record_time > latest_recorder.last_record_time:
                    latest_recorder = state_recorder
                    target_name = name

            result.append(target_name)

        return result

    def switch_by_agent_name(self, agent_name: str, update_time: float, update_state: bool = True) -> Tuple[int, List[StateRecord]]:
        """
        :param agent_name:
        :param update_time:
        :param update_state:
        :return:
        """
        switch_agent = None
        for agent_enum in AgentEnum:
            if agent_enum.value.agent_name == agent_name:
                switch_agent = agent_enum.value
                break
        if switch_agent is None:
            return 0, []

        target_agent_pos = self.team_info.get_agent_pos(switch_agent)
        if target_agent_pos == 2:  # See code.
            return target_agent_pos, self.switch_next_agent(update_time, update_state=update_state, check_agent=True)
        elif target_agent_pos == 3:  # See code.
            return target_agent_pos, self.switch_prev_agent(update_time, update_state=update_state, check_agent=True)
        else:
            return 0, []

    def _force_reconstruct_agent_states(self, new_front_agent_name: str, update_time: float) -> List[StateRecord]:
        """
        Forcefully reconstruct all agent states to ensure the front agent state is absolutely correct.
        This method rearranges the team list and then generates states for all agents.
        :param new_front_agent_name: name of the new front agent
        :param update_time: update time
        :return: list of state records to apply
        """
        with self.team_info.update_agent_lock:
            if not self.team_info.agent_list:
                return []

            # ，
            if (self.team_info.agent_list[0].agent and
                    self.team_info.agent_list[0].agent.agent_name == new_front_agent_name):
                return []

            target_agent_info = None
            other_agent_infos = []
            # ，
            for agent_info in self.team_info.agent_list:
                if agent_info.agent and agent_info.agent.agent_name == new_front_agent_name:
                    target_agent_info = agent_info
                else:
                    other_agent_infos.append(agent_info)

            # ，
            if target_agent_info is None:
                return []

            # ，
            self.team_info.agent_list = [target_agent_info] + other_agent_infos
            self.team_info.agent_update_time = update_time

        # See code.
        return self._get_agent_state_records(update_time, switch=True)

    def _get_agent_state_records(self, update_time: float, switch: bool = False) -> List[StateRecord]:
        """
        :param update_time:
        :param switch: 
        :return:
        """
        state_records = []
        for i in range(len(self.team_info.agent_list)):
            prefix = '前台-' if i == 0 else ('后台-%d-' % i)
            agent_info = self.team_info.agent_list[i]

            # See code.
            agent = agent_info.agent
            if agent is not None:
                state_records.append(StateRecord(prefix + agent.agent_name, update_time))
                state_records.append(StateRecord(prefix + agent.agent_type.value, update_time))

                if i > 0:
                    state_records.append(StateRecord(f'后台-{agent.agent_name}', update_time))
                if i == 0 and switch:
                    state_records.append(StateRecord(f'切换角色-{agent.agent_name}', update_time))
                    state_records.append(StateRecord(f'切换角色-{agent.agent_type.value}', update_time))
                    self._last_switch_agent_time = update_time

                state_records.append(StateRecord(f'{agent.agent_name}-能量', update_time, agent_info.energy))

                # 0.3，
                if update_time - self._last_switch_agent_time >= 0.1:
                    state_records.append(StateRecord(f'{agent.agent_name}-终结技可用', update_time, is_clear=not agent_info.ultimate_ready))
                    state_records.append(StateRecord(f'{agent.agent_name}-特殊技可用', update_time, is_clear=not agent_info.special_ready))

            # See code.
            if i == 0:
                state_records.append(StateRecord(BattleStateEnum.STATUS_SPECIAL_READY.value, update_time, is_clear=not agent_info.special_ready))
                state_records.append(StateRecord(BattleStateEnum.STATUS_ULTIMATE_READY.value, update_time, is_clear=not agent_info.ultimate_ready))

                # See code.
                if (agent_info.ultimate_ready and
                    self.ctx.auto_battle_context.auto_ultimate_enabled and
                    self.ctx.auto_battle_context.auto_op is not None and
                    self.ctx.auto_battle_context.auto_op.is_running):
                    # ，，
                    if update_time - self._last_ultimate_time > 2.0:  # 2，
                        log.info(*log_pt('Detected front character %(p0)s ultimate available, add state [Custom-Ultimate forced release]', agent.agent_name))
                        state_records.append(StateRecord('自定义-终结技被强制释放', update_time, is_clear=False))
                        self._last_ultimate_time = update_time

            state_records.append(StateRecord(f'{prefix}能量', update_time, agent_info.energy))
            state_records.append(StateRecord(f'{prefix}特殊技可用', update_time, is_clear=not agent_info.special_ready))
            state_records.append(StateRecord(f'{prefix}终结技可用', update_time, is_clear=not agent_info.ultimate_ready))

        return state_records

    def after_app_shutdown(self) -> None:
        """
        Operations after app shutdown: close all possible resource operations
        """
        _battle_agent_context_executor.shutdown(wait=False, cancel_futures=True)


def _debug_check_agent_in_parallel():
    from one_dragon.utils import debug_utils
    screen = debug_utils.get_debug_image('517195536-d8b386c2-64bf-4261-8903-3a479af4661b')

    from zzz_od.context.zzz_context import ZContext
    ctx = ZContext()
    ctx.init()
    agent_context = AutoBattleAgentContext(ctx)
    agent_context.init_screen_area()
    agent_context.init_battle_agent_context()
    result_list = agent_context._check_agent_in_parallel(screen)
    print(result_list)
    import time
    agent_context.team_info.update_agent_list(result_list, [], [], [], time.time())
    agent_context.team_info.should_check_all_agents = False
    result_list = agent_context._check_agent_in_parallel(screen)
    print(result_list)


if __name__ == '__main__':
    _debug_check_agent_in_parallel()

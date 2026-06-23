from enum import Enum
from typing import Optional, Union

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.utils import str_utils
from one_dragon.utils.i18_utils import gt
from zzz_od.application.hollow_zero.lost_void.lost_void_challenge_config import LostVoidRegionType
from zzz_od.context.zzz_context import ZContext
from zzz_od.game_data.agent import AgentEnum, Agent


class LostVoidInteractNPC(Enum):

    """
    NPC
    """
    MA_LIN = '玛琳'  # See code.
    AO_FEI_LI_YA = '奥菲莉亚'  # See code.
    LEI = '蕾'  # See code.
    SCGMDYJY = '神出鬼没的研究员'  # 2.0
    A_YUAN = '阿援'  # See code.
    GUAI_ZAI = '乖仔'  # See code.


class LostVoidBoss(Enum):

    """
    BOSS name for final portal interaction
    """
    SHENG_GUI = '终结之役·牲鬼'
    JIE_PEI_TUO = '终结之役·杰佩托'


class LostVoidInteractTarget:

    def __init__(self, name: str, icon: str,
                 is_agent: bool = False,
                 is_npc: bool = False,
                 is_entry: bool = False,
                 is_exclamation: bool = False,
                 is_distance: bool = False,
                 after_battle: bool = False):
        self.name: str = name  # See code.
        self.icon: str = icon  # See code.
        self.is_agent: bool = is_agent  # See code.
        self.is_npc: bool = is_npc  # NPC
        self.is_entry: bool = is_entry  # See code.
        self.is_exclamation: bool = is_exclamation  # See code.
        self.is_distance: bool = is_distance  # See code.
        self.after_battle: bool = after_battle  # See code.




def match_interact_target(ctx: ZContext, ocr_result: str,) -> Optional[LostVoidInteractTarget]:
    """
    @param ctx: 
    @param ocr_result: 
    @return:
    """
    # See code.
    ocr_result = ocr_result.replace('<', '')
    ocr_result = ocr_result.replace('>', '')
    if len(ocr_result) == 0:
        return None

    target_list: list[Union[str, Agent]] = (
            [i.value.value for i in LostVoidRegionType]  # See code.
            + [i.value for i in LostVoidInteractNPC]  # NPC
            + [i.value for i in AgentEnum]  # See code.
            + [i.value for i in LostVoidBoss]  # BOSS
    )
    target_word_list: list[str] = (
        [gt(i.value.value, 'game') for i in LostVoidRegionType]  # See code.
        + [gt(i.value, 'game') for i in LostVoidInteractNPC]  # NPC
        + [gt(i.value.agent_name, 'game') for i in AgentEnum]  # See code.
        + [gt(i.value, 'game') for i in LostVoidBoss]  # BOSS
    )

    idx = str_utils.find_best_match_by_difflib(ocr_result, target_word_list, cutoff=0.6)
    if idx is None:
        return None

    start_idx: int = 0
    end_idx: int = start_idx + len(LostVoidRegionType)

    if start_idx <= idx < end_idx:
        return LostVoidInteractTarget(name=target_list[idx], icon=target_list[idx], is_entry=True)

    start_idx = end_idx
    end_idx = start_idx + len(LostVoidInteractNPC)
    if start_idx <= idx < end_idx:
        return LostVoidInteractTarget(name=target_list[idx], icon='感叹号', is_npc=True)

    start_idx = end_idx
    end_idx = start_idx + len(AgentEnum)
    if start_idx <= idx < end_idx:
        return LostVoidInteractTarget(name=target_list[idx].agent_name, icon='感叹号', is_agent=True)

    start_idx = end_idx
    end_idx = start_idx + len(LostVoidBoss)
    if start_idx <= idx < end_idx:
        return LostVoidInteractTarget(name=target_list[idx], icon=LostVoidRegionType.BOSS.value.value, is_entry=True)

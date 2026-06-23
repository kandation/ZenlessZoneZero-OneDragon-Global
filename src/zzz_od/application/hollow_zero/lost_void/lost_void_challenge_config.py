import os
from enum import Enum

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.config.yaml_config import YamlConfig
from one_dragon.utils import os_utils
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng


class LostVoidRegionType(Enum):
    """
    Note: must match the result names of the recognition model
    """

    ENTRY = ConfigItem(Lng.UI_K_5639F70CA4)
    COMBAT_RESONIUM = ConfigItem(Lng.UI_K_904C7B0FF0)
    COMBAT_GEAR = ConfigItem(Lng.UI_K_7A5E0B28C5)
    COMBAT_COIN = ConfigItem(Lng.UI_K_3054E95C50)
    CHANLLENGE_FLAWLESS = ConfigItem(Lng.UI_K_DECCBCBF92)
    CHANLLENGE_TIME_TRAIL = ConfigItem(Lng.UI_K_75A3D17074)
    CHANLLENGE_ENEMY_TRAIL = ConfigItem(Lng.UI_K_871E02150F)
    ENCOUNTER = ConfigItem(Lng.UI_K_1BD4664EC0)
    PRICE_DIFFERENCE = ConfigItem(Lng.UI_K_3198A367CF)
    REST = ConfigItem(Lng.UI_K_8B41B2D5C5)
    BANGBOO_STORE = ConfigItem(Lng.UI_K_F1D385E254)
    FRIENDLY_TALK = ConfigItem(Lng.UI_K_4EDE095C67)
    ELITE = ConfigItem(Lng.UI_K_1197CA61EB)
    BOSS = ConfigItem(Lng.UI_K_F2CBFAFA62)

    @classmethod
    def from_value(cls, value: str):
        for name in LostVoidRegionType.__members__:
            enum = cls[name]
            if enum.value.value == value:
                return enum
        return LostVoidRegionType.ENTRY


class LostVoidPeriodBuffNo(Enum):
    NO_1 = ConfigItem(Lng.UI_K_0B49520022)
    NO_2 = ConfigItem(Lng.UI_K_872937322F)
    NO_3 = ConfigItem(Lng.UI_K_085FE41CC1)


class LostVoidBuyOnlyPriority(Enum):
    NONE = ConfigItem(Lng.UI_K_6FE470DFA2, value=0)
    NO_1 = ConfigItem(Lng.UI_K_4E01DFD412, value=1)
    NO_2 = ConfigItem(Lng.UI_K_A86047D96C, value=2)
    NO_3 = ConfigItem(Lng.UI_K_118BB95C00, value=3)
    NO_4 = ConfigItem(Lng.UI_K_465D205DE8, value=4)
    ALWAYS = ConfigItem(Lng.UI_K_5A4DD78E05, value=999)


class LostVoidChallengeConfig(YamlConfig):

    def __init__(self, module_name: str, is_mock: bool = False):
        YamlConfig.__init__(
            self,
            module_name,
            sub_dir=['lost_void_challenge'],
            is_mock=is_mock, sample=True, copy_from_sample=False,
        )

        self.old_module_name: str = self.module_name
        self.old_file_path: str = self.file_path

        # See code.
        self._artifact_priority_in_battle: list[str] | None = None

    def copy_new(self) -> None:
        """
        Copy to create a new one
        :return:
        """
        self.module_name = self.module_name + '_copy'
        self.old_module_name = self.module_name
        self.remove_sample()

    def remove_sample(self) -> None:
        """
        sample
        :return:
        """
        self._sample = False
        self.file_path = self._get_yaml_file_path()

    def update_module_name(self, value: str) -> None:
        """
        :param value:
        """
        self.module_name = value
        self._sample = False

        self.save()

    def save(self) -> None:
        if self.old_module_name != self.module_name:
            # See code.
            os.remove(self.old_file_path)
            self.file_path = self._get_yaml_file_path()

        self.old_module_name = self.module_name
        self.old_file_path = self.file_path
        YamlConfig.save(self)

    @property
    def predefined_team_idx(self) -> int:
        # -1
        return self.get('predefined_team_idx', -1)

    @predefined_team_idx.setter
    def predefined_team_idx(self, new_value: int):
        self.update('predefined_team_idx', new_value)

    @property
    def choose_team_by_priority(self) -> bool:
        """
        UP 
        :return:
        """
        return self.get('choose_team_by_priority', False)

    @choose_team_by_priority.setter
    def choose_team_by_priority(self, new_value: bool):
        self.update('choose_team_by_priority', new_value)

    @property
    def manually_choose_agent(self) -> bool:
        """
        Self-select agent switch
:return:
        """
        return self.get('manually_choose_agent', False)

    @manually_choose_agent.setter
    def manually_choose_agent(self, new_value: bool):
        self.update('manually_choose_agent', new_value)

    @property
    def team_info(self) -> list[str]:
        """
        Self-select agent
:return:
        """
        return self.get('team_info', ['unknown', 'unknown', 'unknown'])

    @team_info.setter
    def team_info(self, new_value: list[str]):
        self.update('team_info', new_value)

    @property
    def auto_battle(self) -> str:
        return self.get('auto_battle', '全配队通用')

    @auto_battle.setter
    def auto_battle(self, new_value: str):
        self.update('auto_battle', new_value)

    @property
    def artifact_priority_new(self) -> bool:
        """
        NEW!
        :return:
        """
        return self.get('artifact_priority_new', False)

    @artifact_priority_new.setter
    def artifact_priority_new(self, new_value: bool):
        self.update('artifact_priority_new', new_value)

    @property
    def artifact_priority(self) -> list[str]:
        return self.get('artifact_priority', [])

    @artifact_priority.setter
    def artifact_priority(self, new_value: list[str]):
        self.update('artifact_priority', new_value)

    @property
    def artifact_priority_str(self) -> str:
        return '\n'.join(self.artifact_priority)

    # ,
    @property
    def artifact_priority_in_battle(self) -> list[str] | None:
        if self._artifact_priority_in_battle is None:
            self._artifact_priority_in_battle = self.artifact_priority.copy()
        return self._artifact_priority_in_battle

    def clear_artifact_priority_in_battle(self):
        self._artifact_priority_in_battle = None

    @property
    def artifact_priority_2(self) -> list[str]:
        return self.get('artifact_priority_2', [])

    @artifact_priority_2.setter
    def artifact_priority_2(self, new_value: list[str]):
        self.update('artifact_priority_2', new_value)

    @property
    def artifact_priority_2_str(self) -> str:
        return '\n'.join(self.artifact_priority_2)

    @property
    def region_type_priority(self) -> list[str]:
        return self.get('region_type_priority', [])

    @region_type_priority.setter
    def region_type_priority(self, new_value: list[str]):
        self.update('region_type_priority', new_value)

    @property
    def region_type_priority_str(self) -> str:
        return '\n'.join(self.region_type_priority)

    @property
    def period_buff_no(self) -> str:
        return self.get('period_buff_no', LostVoidPeriodBuffNo.NO_1.value.value)

    @period_buff_no.setter
    def period_buff_no(self, new_value: str):
        self.update('period_buff_no', new_value)

    @property
    def buy_only_priority_1(self) -> int:
        return self.get('buy_only_priority_1', 1)

    @buy_only_priority_1.setter
    def buy_only_priority_1(self, new_value: int):
        self.update('buy_only_priority_1', new_value)

    @property
    def buy_only_priority_2(self) -> int:
        return self.get('buy_only_priority_2', 3)

    @buy_only_priority_2.setter
    def buy_only_priority_2(self, new_value: int):
        self.update('buy_only_priority_2', new_value)

    @property
    def store_gold(self) -> bool:
        """
        @return:
        """
        return self.get('store_gold', True)

    @store_gold.setter
    def store_gold(self, new_value: bool):
        self.update('store_gold', new_value)

    @property
    def store_blood(self) -> bool:
        """
        @return:
        """
        return self.get('store_blood', False)

    @store_blood.setter
    def store_blood(self, new_value: bool):
        self.update('store_blood', new_value)

    @property
    def store_blood_min(self) -> int:
        """
        @return:
        """
        return self.get('store_blood_min', 50)

    @store_blood_min.setter
    def store_blood_min(self, new_value: int):
        self.update('store_blood_min', new_value)

    @property
    def investigation_strategy(self) -> str:
        return self.get('investigation_strategy', '鸣徽狂热战略')

    @investigation_strategy.setter
    def investigation_strategy(self, new_value: str):
        self.update('investigation_strategy', new_value)

    @property
    def chase_new_mode(self) -> bool:
        """
        :return: Whether to prioritize unfinished levels
        """
        return self.get('chase_new_mode', False)

    @chase_new_mode.setter
    def chase_new_mode(self, new_value: bool):
        self.update('chase_new_mode', new_value)


def get_all_lost_void_challenge_config(with_sample: bool = True) -> list[LostVoidChallengeConfig]:
    config_list: list[LostVoidChallengeConfig] = []
    dir_path = os_utils.get_path_under_work_dir('config', 'lost_void_challenge')
    config_name_list = os.listdir(dir_path)
    existed_module_set = set()
    for config_name in config_name_list:
        if not config_name.endswith('.yml'):
            continue
        if config_name.endswith('.sample.yml'):
            if not with_sample:
                continue
            module_name = config_name[:-11]
        else:
            module_name = config_name[:-4]

        if module_name in existed_module_set:
            continue
        existed_module_set.add(module_name)

        try:
            config = LostVoidChallengeConfig(module_name)
            config_list.append(config)
        except Exception:
            log.error(*log_nt('Config file read error, skip %(p0)s', p0=config_name))
    return config_list


def get_lost_void_challenge_new_name() -> str:
    """
    Get the name for the new configuration file
:return:
    """
    prefix: str = '自定义-'
    max_idx: int = 0
    dir_path = os_utils.get_path_under_work_dir('config', 'lost_void_challenge')
    config_name_list = os.listdir(dir_path)
    for config_name in config_name_list:
        if not config_name.endswith('.yml'):
            continue
        if not config_name.startswith(prefix):
            continue
        try:
            idx = int(config_name[len(prefix):-4])
            if idx > max_idx:
                max_idx = idx
        except Exception:
            pass

    return '%s%02d' % (prefix, max_idx + 1)

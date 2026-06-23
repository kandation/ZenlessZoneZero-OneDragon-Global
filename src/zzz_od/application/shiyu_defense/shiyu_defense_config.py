from dataclasses import dataclass

from one_dragon.base.operation.application.application_config import ApplicationConfig
from zzz_od.game_data.agent import DmgTypeEnum


@dataclass
class MultiRoomNodeConfig:
    """Multi-room mode node configuration"""
    room_count: int  # See code.
    screen_template: str  # See code.
    node_area: str  # See code.


# See code.
# key: , value:
MULTI_ROOM_NODES: dict[int, MultiRoomNodeConfig] = {
    5: MultiRoomNodeConfig(
        room_count=3,
        screen_template='新式舆防卫战',
        node_area='节点-05'
    ),
    # See code.
    # 6: MultiRoomNodeConfig(
    #     room_count=3,
    # screen_template='',
    # node_area='-06'
    # ),
}


def is_multi_room_node(node_idx: int) -> bool:
    """Determine whether the node is in multi-room mode"""
    return node_idx in MULTI_ROOM_NODES


def get_multi_room_config(node_idx: int) -> MultiRoomNodeConfig | None:
    """Get the multi-room mode node configuration"""
    return MULTI_ROOM_NODES.get(node_idx)


class ShiyuDefenseTeamConfig:

    def __init__(self, team_idx: int, weakness_list: list[DmgTypeEnum], for_critical: bool = False):
        """
        @param team_idx:
        @param weakness_list:
        """
        self.team_idx: int = team_idx
        self.for_critical: bool = for_critical  # See code.
        self.weakness_list: list[DmgTypeEnum] = weakness_list  # See code.


class ShiyuDefenseConfig(ApplicationConfig):

    def __init__(self, instance_idx: int, group_id: str):
        ApplicationConfig.__init__(
            self,
            app_id='shiyu_defense',
            instance_idx=instance_idx,
            group_id=group_id,
        )

        self.team_list: list[ShiyuDefenseTeamConfig] = []

        self.init_team_list()

    def init_team_list(self) -> None:
        """
        @return:
        """
        self.team_list = []
        team_list = self.get('team_list', [])
        for team_data in team_list:
            team_idx = team_data.get('team_idx', -1)
            for_critical = team_data.get('for_critical', False)
            weakness_list = team_data.get('weakness_list', [])

            team_config = ShiyuDefenseTeamConfig(
                team_idx,
                [DmgTypeEnum.from_name(i) for i in weakness_list],
                for_critical
            )
            self.team_list.append(team_config)

    def save_team_list(self) -> None:
        """
        @return:
        """
        team_list_data = []

        for team_config in self.team_list:
            team_data = {
                'team_idx': team_config.team_idx,
                'for_critical': team_config.for_critical,
                'weakness_list': [i.name for i in team_config.weakness_list],
            }
            team_list_data.append(team_data)

        self.data['team_list'] = team_list_data
        self.save()

    def get_config_by_team_idx(self, team_idx: int) -> ShiyuDefenseTeamConfig:
        """
        Get the corresponding weakness according to the team index
        """
        for config in self.team_list:
            if config.team_idx == team_idx:
                return config

        new_config = ShiyuDefenseTeamConfig(team_idx, [])
        self.team_list.append(new_config)
        return new_config

    def add_weakness(self, team_idx: int, dmg_type: DmgTypeEnum) -> None:
        """
        Add weakness
        """
        team_config = self.get_config_by_team_idx(team_idx)
        if team_config is None:
            return

        if dmg_type in team_config.weakness_list:  # See code.
            return

        team_config.weakness_list.append(dmg_type)
        self.save_team_list()

    def remove_weakness(self, team_idx: int, dmg_type: DmgTypeEnum) -> None:
        """
        Remove weakness
        """
        team_config = self.get_config_by_team_idx(team_idx)
        if team_config is None:
            return

        if dmg_type not in team_config.weakness_list:  # See code.
            return

        team_config.weakness_list.remove(dmg_type)
        self.save_team_list()

    def change_for_critical(self, team_idx: int, for_critical: bool) -> None:
        """
        Modify whether to participate in critical node
        """
        team_config = self.get_config_by_team_idx(team_idx)
        if team_config is None:
            return

        if team_config.for_critical == for_critical:
            return

        team_config.for_critical = for_critical
        self.save_team_list()

    @property
    def critical_max_node_idx(self) -> int:
        return self.get('critical_max_node_idx', 7)

    @critical_max_node_idx.setter
    def critical_max_node_idx(self, value: int) -> None:
        self.update('critical_max_node_idx', value)

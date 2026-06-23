from one_dragon.base.operation.application.application_config import ApplicationConfig
from zzz_od.application.intel_board import intel_board_const


class IntelBoardConfig(ApplicationConfig):

    def __init__(self, instance_idx: int, group_id: str):
        ApplicationConfig.__init__(
            self,
            app_id=intel_board_const.APP_ID,
            instance_idx=instance_idx,
            group_id=group_id,
        )

    @property
    def predefined_team_idx(self) -> int:
        """Predefined team index, -1 means no selection."""
        return self.get('predefined_team_idx', -1)

    @predefined_team_idx.setter
    def predefined_team_idx(self, new_value: int) -> None:
        self.update('predefined_team_idx', new_value)

    @property
    def auto_battle_config(self) -> str:
        """Auto battle config name"""
        return self.get('auto_battle_config', '全配队通用')

    @auto_battle_config.setter
    def auto_battle_config(self, new_value: str) -> None:
        self.update('auto_battle_config', new_value)

    @property
    def exp_grind_mode(self) -> bool:
        """Whether to enable full experience grinding mode. When enabled, completion is determined by experience points instead of intelligence board progress."""
        return self.get('exp_grind_mode', False)

    @exp_grind_mode.setter
    def exp_grind_mode(self, new_value: bool) -> None:
        self.update('exp_grind_mode', new_value)

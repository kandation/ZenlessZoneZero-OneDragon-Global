from typing import Optional

from one_dragon.base.operation.application_run_record import AppRunRecord
from zzz_od.application.shiyu_defense.shiyu_defense_config import ShiyuDefenseConfig


class CriticalNode:

    def __init__(self, node_cnt: int, start_dt: str, end_dt: str):
        """
        Critical node
        """
        self.node_cnt: int = node_cnt  # See code.
        self.start_dt: str = start_dt  # See code.
        self.end_dt: str = end_dt  # See code.


class ShiyuDefenseRunRecord(AppRunRecord):

    def __init__(self, config: ShiyuDefenseConfig, instance_idx: Optional[int] = None, game_refresh_hour_offset: int = 0):
        AppRunRecord.__init__(
            self,
            'shiyu_defense',
            instance_idx=instance_idx,
            game_refresh_hour_offset=game_refresh_hour_offset
        )

        self.config: ShiyuDefenseConfig = config

    @property
    def run_status_under_now(self):
        """
        Run status based on current time display
        :return:
        """
        next_node_idx = self.next_node_idx()
        if next_node_idx is None:
            return AppRunRecord.STATUS_SUCCESS
        elif self._should_reset_by_dt():
            return AppRunRecord.STATUS_WAIT
        else:
            return self.run_status

    def next_node_idx(self) -> Optional[int]:
        """
        Under the current date, the next node index to challenge
        """
        history = self.critical_history
        for i in range(1, self.config.critical_max_node_idx + 1):
            if i not in history:
                return i

    def add_node_finished(self, node_idx: int) -> None:
        """
        @param node_idx:
        @return:
        """
        history = self.critical_history

        if node_idx not in history:
            history.append(node_idx)
            self.data['critical_history'] = history
            self.save()

    @property
    def critical_history(self) -> list[int]:
        """
        Get the completion status of critical nodes
        """
        return self.get('critical_history', [])

    def reset_record(self):
        AppRunRecord.reset_record(self)

        self.data['critical_history'] = []
        self.save()

from one_dragon.base.operation.application_run_record import AppRunRecord


class WorldPatrolRunRecord(AppRunRecord):

    def __init__(self, instance_idx: int | None = None, game_refresh_hour_offset: int = 0):
        self.finished: list[str] = []
        self.time_cost: dict[str, list[float]] = {}
        self.completed_rounds: int = 0
        self.routes_per_round: int = 0
        AppRunRecord.__init__(self, 'world_patrol', instance_idx=instance_idx,
                              game_refresh_hour_offset=game_refresh_hour_offset)
        self.finished = self.get('finished', [])
        self.completed_rounds = self.get('completed_rounds', 0)
        self.routes_per_round = self.get('routes_per_round', 0)

        # （，）
        self.current_round: int = 1
        self.total_rounds: int = 1
        self.round_start_time: float | None = None
        self.round_wait_seconds: float = 0.0
        self.round_wait_start_time: float | None = None

    def reset_record(self):
        AppRunRecord.reset_record(self)
        self.finished = []
        self.completed_rounds = 0
        self.update('finished', self.finished, False)
        self.update('completed_rounds', self.completed_rounds, False)
        self.save()

    def reset_round_timing(self) -> None:
        """Reset this round's timing fields without affecting persistent records like finished, completed_rounds, etc."""
        self.round_start_time = None
        self.round_wait_seconds = 0.0
        self.round_wait_start_time = None

    def reset_finished(self) -> None:
        """Clear the list of completed routes for the day, does not affect other record fields."""
        self.finished = []
        self.update('finished', self.finished, False)
        self.save()

    def inc_completed_rounds(self) -> None:
        """Daily completed rounds +1, next start uses this to decide which round to continue from."""
        self.completed_rounds += 1
        self.update('completed_rounds', self.completed_rounds, False)
        self.save()

    def set_routes_per_round(self, count: int) -> None:
        """Record the number of routes executed in this task."""
        self.routes_per_round = count
        self.update('routes_per_round', self.routes_per_round, False)
        self.save()

    def add_record(self, route_id: str):
        self.finished.append(route_id)
        if route_id not in self.time_cost:
            self.time_cost[route_id] = []
        while len(self.time_cost[route_id]) > 3:
            self.time_cost[route_id].pop(0)

        self.update('dt', self.dt, False)
        self.update('finished', self.finished, False)
        self.save()

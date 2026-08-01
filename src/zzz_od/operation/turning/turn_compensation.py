from one_dragon.utils import cal_utils
from zzz_od.controller.zzz_pc_controller import ZPcController


class AngleTurnCompensator:
    """Runtime angle turn compensation session, does not write back to configuration."""

    _ANGLE_EPSILON: float = 1e-6
    _MIN_SCALE: float = 0.5
    _MAX_SCALE: float = 2.0
    _MAX_SCALE_CHANGE: float = 0.1
    _MIN_ANGLE_FOR_REVERSE_UNFOLD: float = 150

    def __init__(self, controller: ZPcController) -> None:
        """Create an independent runtime compensation session."""
        self.controller: ZPcController = controller
        self.scale: float = 1.0
        # ，
        self.last_source_angle: float | None = None
        self.last_effective_angle_diff: float | None = None

    def reset(self) -> None:
        """Clear compensation ratio and previous turn samples."""
        self.scale = 1.0
        self.clear_pending_sample()

    def clear_pending_sample(self) -> None:
        """Clear pending turn samples from the previous round that haven't been learned yet, retain compensation ratio."""
        self.last_source_angle = None
        self.last_effective_angle_diff = None

    def learn(self, source_angle: float, effective_angle_diff: float, current_angle: float) -> None:
        """Update runtime compensation ratio using the heading change before and after turning."""
        if abs(effective_angle_diff) <= self._ANGLE_EPSILON:
            return

        # scale；，
        observed_angle_change = self._observed_angle_change(
            source_angle,
            effective_angle_diff,
            current_angle,
        )
        if abs(observed_angle_change) <= self._ANGLE_EPSILON or observed_angle_change * effective_angle_diff <= 0:
            return

        scale_change = effective_angle_diff / observed_angle_change - self.scale
        clipped_change = max(-self._MAX_SCALE_CHANGE, min(scale_change, self._MAX_SCALE_CHANGE))
        self.scale = max(self._MIN_SCALE, min(self.scale + clipped_change, self._MAX_SCALE))

    def turn_from_angle(self, source_angle: float, angle_diff: float) -> float:
        """Learn from the previous round using the current heading, then issue the current turn and record the sample."""
        if self.last_source_angle is not None and self.last_effective_angle_diff is not None:
            self.learn(self.last_source_angle, self.last_effective_angle_diff, source_angle)
        self.last_source_angle = source_angle
        self.last_effective_angle_diff = self.turn(angle_diff)
        return self.last_effective_angle_diff

    def turn(self, angle_diff: float, max_abs_angle_diff: float | None = None) -> float:
        """Issue a turn based on the current compensation ratio and return the actual issued angle."""
        effective_angle_diff = angle_diff * self.scale
        if max_abs_angle_diff is not None:
            effective_angle_diff = max(-max_abs_angle_diff, min(effective_angle_diff, max_abs_angle_diff))
        self.controller.turn_by_angle_diff(effective_angle_diff)
        return effective_angle_diff

    def _observed_angle_change(
        self,
        source_angle: float,
        effective_angle_diff: float,
        current_angle: float,
    ) -> float:
        """
        Compute the actual heading change, unwrapping across 180 degrees if necessary.

        angle_delta returns the shortest angle in [-180, 180]; e.g., turning from 0 to 185 degrees returns -175.
        Only when both command and observed changes are close to ±180 degrees, the reversed observation is unwrapped; for small turns in reverse direction, the sign is kept so that learn can skip it.
        """
        observed_angle_change = cal_utils.angle_delta(source_angle, current_angle)
        if observed_angle_change * effective_angle_diff >= 0:
            return observed_angle_change

        if (
            abs(effective_angle_diff) < self._MIN_ANGLE_FOR_REVERSE_UNFOLD
            or abs(observed_angle_change) < self._MIN_ANGLE_FOR_REVERSE_UNFOLD
        ):
            return observed_angle_change
        if effective_angle_diff > 0:
            return observed_angle_change + 360
        return observed_angle_change - 360

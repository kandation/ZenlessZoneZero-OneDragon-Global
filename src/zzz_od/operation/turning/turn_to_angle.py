from one_dragon.base.operation.operation import Operation
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import cal_utils
from one_dragon.i18n import Lng


def turn_to_angle(
    operation: Operation,
    target_angle: float,
    turn_status: str,
    angle_threshold: float = 2.0,
    turn_wait: float = 0.5,
) -> OperationRoundResult:
    """
    Turn to target angle, return retry if not yet in position for node re-entry.

    Returning success only means heading is ready; subsequent actions like moving forward or interacting are decided by the caller.
    """
    mini_map = operation.ctx.world_patrol_service.cut_mini_map(operation.last_screenshot)
    if not mini_map.play_mask_found:
        return operation.round_retry(status=Lng.STATUS_K_FE72DA43E8, wait=1)

    current_angle = mini_map.view_angle
    if current_angle is None:
        return operation.round_retry(status=Lng.STATUS_K_242CFC5F9E, wait=1)

    angle_diff = cal_utils.angle_delta(current_angle, target_angle)
    if abs(angle_diff) > angle_threshold:
        operation.turn_compensator.turn_from_angle(current_angle, angle_diff)
        return operation.round_retry(status=turn_status, wait=turn_wait)

    return operation.round_success()

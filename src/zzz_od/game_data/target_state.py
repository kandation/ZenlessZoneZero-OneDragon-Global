from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class TargetCheckWay(Enum):
    """
    Defines how to interpret results returned by the CV pipeline
    """

    CONTOUR_COUNT_IN_RANGE = "contour_count_in_range"
    CONNECTED_AREA_WIDTH_RATIO = "connected_area_width_ratio"
    CONNECTED_AREA_LENGTH_RATIO = "connected_area_length_ratio"
    TEMPLATE_MATCH_CONFIDENCE = "template_match_confidence"
    OCR_RESULT_AS_NUMBER = "ocr_result_as_number"
    OCR_TEXT_CONTAINS = "ocr_text_contains"
    OCR_TEXT_SIMILARITY = "ocr_text_similarity"  # See code.
    CONTOUR_LENGTH_AS_RATIO = "contour_length_as_ratio"  # ：
    MAP_CONTOUR_LENGTH_TO_PERCENT = "map_contour_length_to_percent"


@dataclass
class TargetStateDef:
    """
    State interpreter: defines how to extract a specific state from a CV result.
    """

    state_name: str
    check_way: TargetCheckWay
    check_params: Dict[str, Any] = field(default_factory=dict)
    # ，False
    clear_on_miss: bool = False


@dataclass
class DetectionTask:
    """
    Detection task group: defines a complete, schedulable detection activity.
    """

    task_id: str
    pipeline_name: str
    state_definitions: List[TargetStateDef]
    enabled: bool = True
    interval: float = 1.0
    is_async: bool = False
    # See code.
    dynamic_interval_config: dict = field(default_factory=dict)


# See code.
# See code.
DETECTION_TASKS: List[DetectionTask] = [
    # 1:
    DetectionTask(
        task_id="lock_on",
        pipeline_name="lock-far",
        interval=0,  # ，yml > 0
        dynamic_interval_config={
            "state_to_watch": "目标-近距离锁定",
            "interval_if_state": 1.0,  # 1
            "interval_if_not_state": 0,
            "kwarg_if_state": "check_lock_interval_locked",
            "kwarg_if_not_state": "check_lock_interval_unlocked",
        },
        state_definitions=[
            TargetStateDef(
                "目标-近距离锁定",
                TargetCheckWay.CONTOUR_COUNT_IN_RANGE,
                {"min_count": 2},
                clear_on_miss=False,
            ),
        ],
    ),
    # 2:  (OCR，)
    DetectionTask(
        task_id="abnormal_statuses",
        pipeline_name="ocr-abnormal",
        enabled = False,  # See code.
        interval = 0,     # ，yml > 0
        is_async = True,
        state_definitions=[
            TargetStateDef(
                "目标-异常-灼烧",
                TargetCheckWay.OCR_TEXT_SIMILARITY,
                {"expected_texts": ["灼烧"], "threshold": 0.5},
                clear_on_miss=False,
            ),
            TargetStateDef(
                "目标-异常-冻结",
                TargetCheckWay.OCR_TEXT_SIMILARITY,
                {"expected_texts": ["冻结"], "threshold": 0.5},
                clear_on_miss=False,
            ),
            TargetStateDef(
                "目标-异常-霜灼",
                TargetCheckWay.OCR_TEXT_SIMILARITY,
                {"expected_texts": ["霜灼"], "threshold": 0.5},
                clear_on_miss=False,
            ),
            TargetStateDef(
                "目标-异常-感电",
                TargetCheckWay.OCR_TEXT_SIMILARITY,
                {"expected_texts": ["感电"], "threshold": 0.5},
                clear_on_miss=False,
            ),
            TargetStateDef(
                "目标-异常-碎冰",
                TargetCheckWay.OCR_TEXT_SIMILARITY,
                {"expected_texts": ["碎冰"], "threshold": 0.5},
                clear_on_miss=False,
            ),
            TargetStateDef(
                "目标-异常-侵蚀",
                TargetCheckWay.OCR_TEXT_SIMILARITY,
                {"expected_texts": ["侵蚀"], "threshold": 0.5},
                clear_on_miss=False,
            ),
            TargetStateDef(
                "目标-异常-强击",
                TargetCheckWay.OCR_TEXT_SIMILARITY,
                {"expected_texts": ["强击"], "threshold": 0.5},
                clear_on_miss=False,
            ),
        ],
    ),
    # 3:
    DetectionTask(
        task_id="boss_stun_by_length",
        pipeline_name="boss_stun_line",  # See code.
        interval=0,
        enabled = False,  # See code.
        is_async=True,
        state_definitions=[
            TargetStateDef(
                "强敌-失衡值",
                TargetCheckWay.MAP_CONTOUR_LENGTH_TO_PERCENT,
                check_params={
                    "full_value_length": 100,  # 100%
                    "empty_value_length": 0,  # 0%
                },
                clear_on_miss=True,
            ),
        ],
    ),
]

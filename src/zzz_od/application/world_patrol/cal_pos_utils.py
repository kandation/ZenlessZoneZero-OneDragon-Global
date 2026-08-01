from cv2.typing import MatLike

from one_dragon.base.geometry.point import Point
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.matcher.match_result import MatchResult
from one_dragon.utils import cv2_utils


def cal_pos(
        large_map: MatLike,
        mini_map: MatLike,
        last_pos: Point | None = None,
) -> MatchResult | None:
    """
    Args:
        large_map: 
        mini_map: 
        last_pos: 

    Returns:
        MatchResult:
    """
    if last_pos is None:
        source = large_map
        rect = None
    else:
        rect = Rect(
            last_pos.x - mini_map.shape[1] * 2,
            last_pos.y - mini_map.shape[0] * 2,
            last_pos.x + mini_map.shape[1] * 2,
            last_pos.y + mini_map.shape[0] * 2,
        )
        source, rect = cv2_utils.crop_image(large_map, rect)

    mrl = cv2_utils.match_template(
        source=source,
        template=mini_map,
        threshold=0.1,
        ignore_inf=True,
    )

    if rect is not None:
        mrl.add_offset(rect.left_top)

    return mrl.max

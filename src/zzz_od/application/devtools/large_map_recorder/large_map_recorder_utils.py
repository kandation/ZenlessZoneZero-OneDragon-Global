import os

import cv2
import numpy as np
from cv2.typing import MatLike

from one_dragon.base.geometry.point import Point
from one_dragon.base.matcher.match_result import MatchResult, MatchResultList
from one_dragon.utils import cv2_utils, cal_utils
from zzz_od.application.devtools.large_map_recorder.large_map_recorder_wrapper import LargeMapSnapshot, MiniMapSnapshot
from zzz_od.application.world_patrol.world_patrol_area import WorldPatrolLargeMapIcon, WorldPatrolLargeMap
from zzz_od.context.zzz_context import ZContext
from zzz_od.application.world_patrol import cal_pos_utils
from zzz_od.application.world_patrol.mini_map_wrapper import MiniMapWrapper


def get_mini_map_circle_mask(d: int) -> MatLike:
    """
    Args:
        d: 

    Returns:
        MatLike:
    """
    r = d // 2
    circle_mask: MatLike = np.zeros((d, d), dtype=np.uint8)
    cv2.circle(circle_mask, [r, r], r - 7, [255], -1)
    cv2.circle(circle_mask, [207, 189], 50, [0], -1)
    return circle_mask


def get_mini_map_in_circle(mini_map: MiniMapSnapshot) -> MiniMapSnapshot:
    """
    Args:
        mini_map: 

    Returns:
        MiniMapSnapshot:
    """
    road_mask = mini_map.road_mask
    circle_mask: MatLike = get_mini_map_circle_mask(road_mask.shape[0])
    road_mask = cv2.bitwise_and(road_mask, circle_mask)
    road_mask = cv2_utils.connection_erase(road_mask, erase_white=False)  # See code.
    road_mask = cv2_utils.connection_erase(road_mask, erase_white=True)  # See code.

    return MiniMapSnapshot(
        road_mask,
        [] + mini_map.icon_list
    )

def merge_large_map(
        large_map: LargeMapSnapshot,
        mini_map: MiniMapSnapshot,
        pos_mr: MatchResult,
) -> LargeMapSnapshot:
    """
    Args:
        large_map: 
        mini_map: 
        pos_mr: 

    Returns:
        MatLike: 
        Point:
    """
    to_use: MiniMapSnapshot = get_mini_map_in_circle(mini_map)

    # ，3x3，
    if large_map is None:
        return _initialize_large_map(to_use)

    # See code.
    if pos_mr is None:
        return large_map

    # See code.
    merged_map = _merge_at_position(large_map, to_use, pos_mr)

    # See code.
    final_map = _expand_edges_if_needed(merged_map, (to_use.road_mask.shape[0], to_use.road_mask.shape[1]))

    return final_map


def _initialize_large_map(mini_map: MiniMapSnapshot) -> LargeMapSnapshot:
    """
    Initialize large map, create a space of 3x3 mini-map size, place the first mini map at center

    Args:
        mini_map: mini map

    Returns:
        LargeMapSnapshot: initialized large map
    """
    mask_height, mask_width = mini_map.road_mask.shape[:2]

    # 3x3
    large_height = mask_height * 3
    large_width = mask_width * 3

    # （0）
    large_map = np.zeros((large_height, large_width), dtype=np.uint8)

    # See code.
    center_y = mask_height  # y
    center_x = mask_width   # x

    large_map[center_y:center_y + mask_height, center_x:center_x + mask_width] = mini_map.road_mask

    icon_list = []
    for icon_name, icon_pos in mini_map.icon_list:
        adjusted_pos = icon_pos + Point(center_x, center_y)
        icon_list.append(WorldPatrolLargeMapIcon(
            icon_name='',
            template_id=icon_name,
            lm_pos=[adjusted_pos.x, adjusted_pos.y],
            tp_pos=None,
        ))

    # Create a temporary WorldPatrolLargeMap to pass to LargeMapSnapshot
    temp_world_patrol_map = WorldPatrolLargeMap(
        area_full_id="",  # Empty area_full_id for initialization
        road_mask=large_map,
        icon_list=icon_list
    )

    return LargeMapSnapshot(
        world_patrol_large_map=temp_world_patrol_map,
        pos_after_merge=Point(center_x, center_y) + Point(mask_width // 2, mask_height // 2),
    )


def _merge_at_position(
        large_map: LargeMapSnapshot,
        mini_map: MiniMapSnapshot,
        pos_mr: MatchResult,
        copy_road: bool = False,
) -> LargeMapSnapshot:
    """
    Args:
        large_map: 
        mini_map: 
        pos_mr:  (x, y)
        copy_road: 

    Returns:
        LargeMapSnapshot:
    """
    x = pos_mr.x
    y = pos_mr.y

    # See code.
    merged_road_mask = large_map.road_mask.copy()

    if copy_road:
        mask_height, mask_width = mini_map.road_mask.shape[:2]

        # ，
        merged_road_mask[y:y + mask_height, x:x + mask_width] = cv2.bitwise_or(
            merged_road_mask[y:y + mask_height, x:x + mask_width],
            mini_map.road_mask,
        )

    icon_list: list[WorldPatrolLargeMapIcon] = [
        WorldPatrolLargeMapIcon(
            icon_name=icon.icon_name,
            template_id=icon.template_id,
            lm_pos=[icon.lm_pos.x, icon.lm_pos.y],
            tp_pos=[icon.tp_pos.x, icon.tp_pos.y] if icon.tp_pos else None,
        )
        for icon in large_map.icon_list
    ]

    for icon_name, icon_pos in mini_map.icon_list:
        new_icon_pos = icon_pos + Point(x, y)
        existed: bool = False
        for old_icon in icon_list:
            if icon_name != old_icon.template_id:
                continue
            if cal_utils.distance_between(old_icon.lm_pos, new_icon_pos) > 10:
                continue
            existed = True
            break

        if not existed:
            icon_list.append(WorldPatrolLargeMapIcon(
                icon_name='',
                template_id=icon_name,
                lm_pos=[new_icon_pos.x, new_icon_pos.y],
                tp_pos=None,
            ))

    # Create a temporary WorldPatrolLargeMap to pass to LargeMapSnapshot
    temp_world_patrol_map = WorldPatrolLargeMap(
        area_full_id=large_map.area_full_id,
        road_mask=merged_road_mask,
        icon_list=icon_list
    )

    return LargeMapSnapshot(
        world_patrol_large_map=temp_world_patrol_map,
        pos_after_merge=pos_mr.center,
    )


def _expand_edges_if_needed(
        large_map: LargeMapSnapshot,
        mask_shape: tuple[int, int]
) -> LargeMapSnapshot:
    """
    Check large map edges, if edge area is occupied, expand the large map to keep a blank area of one mini-map length at the edge

    Args:
        large_map: large map
        mask_shape: shape of mini map (height, width)

    Returns:
        LargeMapSnapshot: possibly expanded large map
    """
    road_mask = large_map.road_mask
    mask_height, mask_width = mask_shape
    large_height, large_width = road_mask.shape[0], road_mask.shape[1]

    # ，
    expand_top = expand_bottom = expand_left = expand_right = 0

    # （，）
    edge_thickness_h = mask_height // 2
    edge_thickness_w = mask_width // 2

    # See code.
    if np.any(road_mask[:edge_thickness_h, :] > 0):
        expand_top = mask_height

    # See code.
    if np.any(road_mask[-edge_thickness_h:, :] > 0):
        expand_bottom = mask_height

    # See code.
    if np.any(road_mask[:, :edge_thickness_w] > 0):
        expand_left = mask_width

    # See code.
    if np.any(road_mask[:, -edge_thickness_w:] > 0):
        expand_right = mask_width

    # ，
    if expand_top == 0 and expand_bottom == 0 and expand_left == 0 and expand_right == 0:
        return large_map

    # See code.
    new_height = large_height + expand_top + expand_bottom
    new_width = large_width + expand_left + expand_right

    # See code.
    expanded_map = np.zeros((new_height, new_width), dtype=np.uint8)

    # See code.
    expanded_map[expand_top:expand_top + large_height,
                 expand_left:expand_left + large_width] = road_mask

    left_top = Point(expand_left, expand_top)
    new_icon_list = [
        WorldPatrolLargeMapIcon(
            icon_name=icon.icon_name,
            template_id=icon.template_id,
            lm_pos=[icon.lm_pos.x + left_top.x, icon.lm_pos.y + left_top.y],
            tp_pos=[icon.tp_pos.x + left_top.x, icon.tp_pos.y + left_top.y] if icon.tp_pos else None,
        )
        for icon in large_map.icon_list
    ]

    # Create a temporary WorldPatrolLargeMap to pass to LargeMapSnapshot
    temp_world_patrol_map = WorldPatrolLargeMap(
        area_full_id=large_map.area_full_id,
        road_mask=expanded_map,
        icon_list=new_icon_list
    )

    return LargeMapSnapshot(
        world_patrol_large_map=temp_world_patrol_map,
        pos_after_merge=large_map.pos_after_merge + left_top,
    )


def get_large_map_display(
        ctx: ZContext,
        large_map: LargeMapSnapshot | None,
) -> MatLike:
    """
    RGB 

    Args:
        ctx: 
        large_map: 

    Returns:
        MatLike:
    """
    if large_map is None:
        return None
    to_display = cv2.cvtColor(large_map.road_mask, cv2.COLOR_GRAY2RGB)
    for icon in large_map.icon_list:
        template = ctx.template_loader.get_template('map', icon.template_id)
        if template is None:
            continue

        # See code.
        left_top_x = icon.lm_pos.x - template.raw.shape[1] // 2
        left_top_y = icon.lm_pos.y - template.raw.shape[0] // 2

        # (ROI)
        y_start, y_end = left_top_y, left_top_y + template.raw.shape[0]
        x_start, x_end = left_top_x, left_top_x + template.raw.shape[1]
        roi = to_display[y_start:y_end, x_start:x_end]

        mask_condition = template.mask > 0

        # ， True  ROI。
        # NumPy 。
        roi[mask_condition] = template.raw[mask_condition]

    return to_display


def create_mini_map_snapshot(
        ctx: ZContext,
        new_mini_map: MiniMapWrapper,
        icon_threshold: float = 0.7,
) -> MiniMapSnapshot:
    """
    Create a mini map snapshot

    Args:
        ctx: context
        new_mini_map: mini map screenshot
        icon_threshold: icon matching threshold, default 0.7

    Returns:
        MiniMapSnapshot: mini map snapshot
    """
    icon_list: list[tuple[str, Point]] = []
    all_mrl = MatchResultList(only_best=False)
    for i in range(1, 100):
        template = ctx.template_loader.get_template('map', f'map_icon_{i:02d}')
        if template is None:
            break

        mrl = cv2_utils.match_template(
            source=new_mini_map.rgb,
            template=template.raw,
            mask=template.mask,
            threshold=icon_threshold,
            only_best=False,
            ignore_inf=True
        )
        for mr in mrl:
            mr.data = template.template_id
            all_mrl.append(mr)

    for mr in all_mrl:
        # See code.
        icon_list.append((mr.data, mr.rect.center))

    return MiniMapSnapshot(
        new_mini_map.road_mask,
        icon_list,
    )


def merge_mini_map(
        merge: MiniMapSnapshot,
        new_mini_map: MiniMapSnapshot,
) -> MiniMapSnapshot:
    """
    Merge two mini maps, need to be obtained by rotating the view at the same location

    Args:
        merge: previously merged result
        new_mini_map: new mini map screenshot

    Returns:
        MiniMapSnapshot: merged mini map
    """
    icon_list: list[tuple[str, Point]] = []
    for new_icon_name, new_icon_point in (new_mini_map.icon_list + merge.icon_list):
        existed = False
        for old_icon_name, old_icon_point in icon_list:
            if new_icon_name != old_icon_name:
                continue
            if cal_utils.distance_between(new_icon_point, old_icon_point) > 10:
                continue
            existed = True
            break

        if existed:
            continue

        icon_list.append((new_icon_name, new_icon_point))

    return MiniMapSnapshot(
        cv2.bitwise_or(merge.road_mask, new_mini_map.road_mask),
        icon_list,
    )


def get_mini_map_display(
        ctx: ZContext,
        mini_map: MiniMapSnapshot,
) -> MatLike:
    """
    RGB 

    Args:
        ctx: 
        mini_map: 

    Returns:
        MatLike:
    """
    to_display = cv2.cvtColor(mini_map.road_mask, cv2.COLOR_GRAY2RGB)
    for icon_name, icon_point in mini_map.icon_list:
        template = ctx.template_loader.get_template('map', icon_name)
        if template is None:
            continue

        # See code.
        left_top_x = icon_point.x - template.raw.shape[1] // 2
        left_top_y = icon_point.y - template.raw.shape[0] // 2

        # (ROI)
        y_start, y_end = left_top_y, left_top_y + template.raw.shape[0]
        x_start, x_end = left_top_x, left_top_x + template.raw.shape[1]
        roi = to_display[y_start:y_end, x_start:x_end]

        mask_condition = template.mask > 0

        # ， True  ROI。
        # NumPy 。
        roi[mask_condition] = template.raw[mask_condition]

    return to_display


def cal_pos(
        ctx: ZContext,
        large_map: LargeMapSnapshot,
        mini_map: MiniMapSnapshot,
        last_pos: Point,
        use_icon: bool,
) -> MatchResult | None:
    """
    Args:
        ctx: 
        large_map: 
        mini_map: 
        last_pos: 
        use_icon: 

    Returns:
        MatchResult:
    """
    if use_icon:
        result = cal_pos_by_icon(ctx, large_map, mini_map, last_pos)
        if result is not None:
            return result
    return cal_pos_by_road(ctx, large_map, mini_map, last_pos)


def cal_pos_by_icon(
        ctx: ZContext,
        large_map: LargeMapSnapshot,
        mini_map: MiniMapSnapshot,
        last_pos: Point,
) -> MatchResult | None:
    """
    Args:
        ctx: 
        large_map: 
        mini_map: 
        last_pos: 

    Returns:
        MatchResult:
    """
    x1 = last_pos.x - mini_map.road_mask.shape[1] * 2
    x2 = last_pos.x + mini_map.road_mask.shape[1] * 2
    y1 = last_pos.y - mini_map.road_mask.shape[0] * 2
    y2 = last_pos.y + mini_map.road_mask.shape[0] * 2

    match_list: list[MatchResult] = []
    for large_map_icon in large_map.icon_list:
        if large_map_icon.lm_pos.x < x1 or large_map_icon.lm_pos.x > x2:
            continue
        if large_map_icon.lm_pos.y < y1 or large_map_icon.lm_pos.y > y2:
            continue

        for mini_map_icon_name, mini_map_icon_point in mini_map.icon_list:
            if mini_map_icon_name != large_map_icon.template_id:
                continue
            new_point = large_map_icon.lm_pos - mini_map_icon_point
            new_mr = MatchResult(
                1,
                new_point.x,
                new_point.y,
                mini_map.road_mask.shape[1],
                mini_map.road_mask.shape[0],
            )

            merged = False
            for old_mr in match_list:
                if cal_utils.distance_between(new_mr.left_top, old_mr.left_top) < 10:
                    old_mr.confidence += 1
                    merged = True
                    break
            if not merged:
                match_list.append(new_mr)

    if len(match_list) == 0:
        return None

    match_list.sort(key=lambda x: x.confidence, reverse=True)
    max_confidence_list = [x for x in match_list if x.confidence == match_list[0].confidence]
    if len(max_confidence_list) == 1:
        return max_confidence_list[0]

    # See code.
    template = get_mini_map_in_circle(mini_map)
    for mr in max_confidence_list:
        source_part = large_map.road_mask[
                   mr.left_top.y:mr.left_top.y + template.road_mask.shape[0],
                   mr.left_top.x:mr.left_top.x + template.road_mask.shape[1]
                   ]
        # =
        mr.confidence = -cv2.absdiff(source_part, template.road_mask).sum()

    # See code.
    return max(max_confidence_list, key=lambda x: x.confidence)


def cal_pos_by_road(
        ctx: ZContext,
        large_map: LargeMapSnapshot,
        mini_map: MiniMapSnapshot,
        last_pos: Point,
) -> MatchResult | None:
    """
    Args:
        ctx: 
        large_map: 
        mini_map: 
        last_pos: 

    Returns:
        MatchResult:
    """
    return cal_pos_utils.cal_pos(
        large_map.road_mask,
        mini_map.road_mask,
        last_pos,
    )


def __debug():
    from zzz_od.context.zzz_context import ZContext
    ctx = ZContext()
    ctx.init_by_config()

    from one_dragon.utils import debug_utils
    screen1 = debug_utils.get_debug_image('_1753027579068')
    mm1 = ctx.world_patrol_service.cut_mini_map(screen1)
    mm1 = get_mini_map_in_circle(mm1.road_mask)
    from one_dragon.utils import cv2_utils
    cv2_utils.show_image(mm1, win_name='mm', wait=0)
    large_map = merge_large_map(None, mm1, None)
    cv2_utils.show_image(large_map, win_name='large_map', wait=0)


def __debug_read_extract():
    from one_dragon.utils import os_utils
    base_dir = os_utils.get_path_under_work_dir('.debug', 'extract')
    for file_name in os.listdir(base_dir):
        if not file_name.endswith('.png'):
            continue
        if file_name.endswith('_gray.png'):
            continue

        image = cv2.imread(os.path.join(base_dir, file_name), cv2.IMREAD_UNCHANGED)
        gray = image[:, :, 0]
        alpha = image[:, :, 3]
        road_mask = cv2.bitwise_and(gray, alpha)

        temp_world_patrol_map = WorldPatrolLargeMap("", road_mask, [])
        lm = LargeMapSnapshot(temp_world_patrol_map, Point(0, 0))
        new_file_name = f'{os.path.splitext(file_name)[0]}_gray.png'
        cv2_utils.save_image(lm.road_mask, os.path.join(base_dir, new_file_name))


if __name__ == '__main__':
    __debug_read_extract()

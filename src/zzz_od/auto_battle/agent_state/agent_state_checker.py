import cv2
import numpy as np
from cv2.typing import MatLike
from typing import Optional

from one_dragon.utils import cv2_utils
from zzz_od.context.zzz_context import ZContext
from zzz_od.game_data.agent import AgentStateDef
from one_dragon.utils.log_utils import log

def get_template(ctx: ZContext, state_def: AgentStateDef,
                 total: Optional[int] = None, pos: Optional[int] = None):
    """
    :param ctx: 
    :param state_def: 
    :param total: 
    :param pos:  1
    :return:
    """
    if total is None or pos is None:
        template_id = state_def.template_id
    else:
        if total == 2 and pos == 2:  # 22
            template_id = ('%s_%d_%d' % (state_def.template_id, total, pos))
        else:
            template_id = ('%s_%d_%d' % (state_def.template_id, 3, pos))
    template = ctx.template_loader.get_template('agent_state', template_id)
    return template


def check_cnt_by_color_range(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    """
    Within the specified region, determine the number of connected components by color.
    :param ctx: context
    :param screen: game screen
    :param state_def: agent state definition
    :param total: total number of agents
    :param pos: agent position (1-indexed)
    :return:
    """
    template = get_template(ctx, state_def, total, pos)
    if template is None:
        return 0
    part = cv2_utils.crop_image_only(screen, template.get_template_rect_by_point())
    to_check = cv2.bitwise_and(part, part, mask=template.mask)

    mask = filter_by_color(to_check, state_def)
    mask = cv2_utils.dilate(mask, 2)
    # cv2_utils.show_image(mask, wait=0)

    # See code.
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)

    # See code.
    count = 0
    for i in range(1, num_labels):
        if stats[i, cv2.CC_STAT_AREA] >= state_def.connect_cnt:
            count += 1

    return count


def check_exist_by_color_range(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    """
    Within the specified region, determine if any component exists by color.
    :param ctx: context
    :param screen: game screen
    :param state_def: agent state definition
    :param total: total number of agents
    :param pos: agent position (1-indexed)
    :return: 1 if exists, 0 if not
    """
    cnt = check_cnt_by_color_range(ctx, screen, state_def, total, pos)
    return 1 if cnt > 0 else 0


def check_length_by_background_gray(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    """
    Within the specified region, infer the length of the horizontal bar using the background gray intensity.
    :param ctx: context
    :param screen: game screen
    :param state_def: agent state definition
    :param total: total number of agents
    :param pos: agent position (1-indexed)
    :return: 0~100
    """
    template = get_template(ctx, state_def, total, pos)
    if template is None:
        return 0
    part = cv2_utils.crop_image_only(screen, template.get_template_rect_by_point())
    # 1
    to_check = part

    gray = cv2.cvtColor(to_check, cv2.COLOR_RGB2GRAY).mean(axis=0)
    mask = (gray >= state_def.lower_color) & (gray <= state_def.upper_color)
    bg_mask_idx = np.where(mask)
    fg_mask_idx = np.where(~mask)
    total_cnt = len(gray)

    bg_left = np.min(bg_mask_idx, initial=total_cnt+1)
    bg_right = np.max(bg_mask_idx, initial=0)

    lg_left = np.min(fg_mask_idx, initial=total_cnt+1)
    lg_right = np.max(fg_mask_idx, initial=0)

    # See code.
    # See code.
    if bg_left < lg_left:  # See code.
        bg_cnt = bg_right - bg_left + 1

        if bg_cnt < 0:
            bg_cnt = 0
        if bg_cnt > total_cnt:
            bg_cnt = total_cnt

        fg_cnt = total_cnt - bg_cnt
    else:  # See code.
        fg_cnt = lg_right - lg_left + 1

        if fg_cnt < 0:
            fg_cnt = 0
        if fg_cnt > total_cnt:
            fg_cnt = total_cnt

    return int(fg_cnt * 100.0 / total_cnt)


def check_length_by_foreground_gray(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    """
    Within the specified region, infer the length of the horizontal bar using the background gray intensity.
    :param ctx: context
    :param screen: game screen
    :param state_def: agent state definition
    :param total: total number of agents
    :param pos: agent position (1-indexed)
    :return: 0~100
    """
    template = get_template(ctx, state_def, total, pos)
    if template is None:
        return 0
    part = cv2_utils.crop_image_only(screen, template.get_template_rect_by_point())
    # 1
    gray = cv2.cvtColor(part, cv2.COLOR_RGB2GRAY).mean(axis=0)
    if state_def.split_color_range is not None:
        split_mask = (gray >= state_def.split_color_range[0]) & (gray <= state_def.split_color_range[1])
        gray = gray[np.where(split_mask == False)]

    mask = (gray >= state_def.lower_color) & (gray <= state_def.upper_color)
    mask_idx = np.where(mask)
    total_cnt = len(gray)

    left = np.min(mask_idx, initial=total_cnt+1)
    right = np.max(mask_idx, initial=0)
    fg_cnt = right - left + 1

    if fg_cnt < 0:
        fg_cnt = 0
    if fg_cnt > total_cnt:
        fg_cnt = total_cnt

    return int(fg_cnt * state_def.max_length / total_cnt)


def check_length_by_foreground_color(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    """
    Within the specified region, calculate the length of the horizontal bar using the foreground (color) intensity.
    :param ctx: context
    :param screen: game screen
    :param state_def: agent state definition
    :param total: total number of agents
    :param pos: agent position (1-indexed)
    :return: 0~100
    """
    template = get_template(ctx, state_def, total, pos)
    if template is None:
        return 0
    part = cv2_utils.crop_image_only(screen, template.get_template_rect_by_point())
    to_check = part

    mask = filter_by_color(to_check, state_def)
    # （）
    white_pixels_coords = cv2.findNonZero(mask)

    if white_pixels_coords is None:
        # ，0
        fg_cnt = 0
    else:
        # boundingRect
        _, _, w, _ = cv2.boundingRect(white_pixels_coords)
        fg_cnt = w # See code.

    total_cnt = part.shape[1] # ，

    # See code.
    if fg_cnt < 0:
        fg_cnt = 0
    # total_cnt ， fg_cnt
    if fg_cnt > total_cnt:
        fg_cnt = total_cnt

    return int(fg_cnt * state_def.max_length / total_cnt)


def check_template_not_found(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    """
    Within the specified region, check if the template is not found.
    :param ctx: context
    :param screen: game screen
    :param state_def: agent state definition
    :param total: total number of agents
    :param pos: agent position (1-indexed)
    :return: 1 if template not found, 0 otherwise
    """
    template = get_template(ctx, state_def, total, pos)
    if template is None:
        return False
    to_check = cv2_utils.crop_image_only(screen, template.get_template_rect_by_point())
    mrl = cv2_utils.match_template(source=to_check, template=template.raw, mask=template.mask,
                                   threshold=state_def.template_threshold)

    return 1 if mrl.max is None else 0


def check_template_found(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    """
    Within the specified region, check if the template is found.
    :param ctx: context
    :param screen: game screen
    :param state_def: agent state definition
    :param total: total number of agents
    :param pos: agent position (1-indexed)
    :return: 1 if template not found, 0 otherwise
    """
    template = get_template(ctx, state_def, total, pos)
    if template is None:
        return False
    to_check = cv2_utils.crop_image_only(screen, template.get_template_rect_by_point())
    mrl = cv2_utils.match_template(source=to_check, template=template.raw, mask=template.mask,
                                   threshold=state_def.template_threshold)

    return 1 if mrl.max is not None else 0


def check_cnt_by_color_channel_max_range(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    """
    Within the specified region, determine the number of connected components using the max of color channels.
    :param ctx: context
    :param screen: game screen
    :param state_def: agent state definition
    :param total: total number of agents
    :param pos: agent position (1-indexed)
    :return:
    """
    template = get_template(ctx, state_def, total, pos)
    if template is None:
        return 0
    part = cv2_utils.crop_image_only(screen, template.get_template_rect_by_point())
    to_check = cv2.bitwise_and(part, part, mask=template.mask)

    r, g, b = cv2.split(to_check)
    max_channel = np.max(np.array([r, g, b]), axis=0)
    mask = cv2.inRange(max_channel, state_def.lower_color, state_def.upper_color)
    mask = cv2_utils.dilate(mask, 2)

    # See code.
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)

    # See code.
    count = 0
    for i in range(1, num_labels):
        if stats[i, cv2.CC_STAT_AREA] >= state_def.connect_cnt:
            count += 1

    return count


def check_exist_by_color_channel_max_range(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    """
    Within the specified region, determine if any component exists using the max of color channels.
    :param ctx: context
    :param screen: game screen
    :param state_def: agent state definition
    :param total: total number of agents
    :param pos: agent position (1-indexed)
    """
    cnt = check_cnt_by_color_channel_max_range(ctx, screen, state_def, total, pos)
    return 1 if cnt > 0 else 0


def check_cnt_by_color_channel_equal_range(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    # 1.
    template = get_template(ctx, state_def, total, pos)
    if template is None:
        return 0
    part = cv2_utils.crop_image_only(screen, template.get_template_rect_by_point())
    to_check = cv2.bitwise_and(part, part, mask=template.mask)

    # 2. RGB
    r, g, b = cv2.split(to_check)
    # See code.
    channel_equal = (r == g) & (g == b)

    # 3.
    equal_points_count = np.sum(channel_equal)

    # 4.
    return 1 if equal_points_count >= state_def.connect_cnt else 0


def check_exist_by_color_channel_equal_range(
        ctx: ZContext,
        screen: MatLike,
        state_def: AgentStateDef,
        total: Optional[int] = None,
        pos: Optional[int] = None
) -> int:
    """
    Within the specified region, determine if any component exists using color channel equality.
    :param ctx: context
    :param screen: game screen
    :param state_def: agent state definition
    :param total: total number of agents
    :param pos: agent position (1-indexed)
    :return: 1 if exists, 0 if not
    """
    # check_cnt_by_color_channel_equal_range
    # 10（1，0）
    return check_cnt_by_color_channel_equal_range(ctx, screen, state_def, total, pos)


def filter_by_color(
    image: MatLike,
    state_def: AgentStateDef,
    color_mode: str = 'auto'
) -> MatLike:
    """
    Filter the image uniformly by color based on the color definition in state_def.
    Correctly handles the cyclic issue of the H channel in HSV space.
    :param image:       image to be filtered (RGB format)
    :param state_def:   state definition
    :param color_mode:  color mode auto/rgb/hsv
    :return:            binary mask image. White for match, black for no match.
    """
    use_hsv = False
    use_rgb = False

    if color_mode == 'auto':
        if state_def.hsv_color is not None and state_def.hsv_color_diff is not None:
            use_hsv = True
        elif state_def.lower_color is not None and state_def.upper_color is not None:
            use_rgb = True
    elif color_mode == 'hsv':
        use_hsv = True
    elif color_mode == 'rgb':
        use_rgb = True

    if use_hsv:
        return cv2_utils.filter_by_color(
            image,
            mode='hsv',
            hsv_color=state_def.hsv_color,
            hsv_diff=state_def.hsv_color_diff
        )
    elif use_rgb:
        return cv2_utils.filter_by_color(
            image,
            mode='rgb',
            lower_rgb=state_def.lower_color,
            upper_rgb=state_def.upper_color
        )
    else:
        # ，mask，
        return np.full((image.shape[0], image.shape[1]), 255, dtype=np.uint8)

from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

from cv2.typing import MatLike

from one_dragon.base.geometry.point import Point
from one_dragon.base.matcher.match_result import MatchResult
from one_dragon.base.screen.screen_area import ScreenArea
from one_dragon.base.screen.screen_info import ScreenInfo
from one_dragon.utils import cv2_utils, str_utils
from one_dragon.i18n.ocr_text import ocr_text

if TYPE_CHECKING:
    from one_dragon.base.operation.one_dragon_context import OneDragonContext


class OcrClickResultEnum(Enum):

    OCR_CLICK_SUCCESS = 1  # OCR
    OCR_CLICK_FAIL = 0  # OCR
    OCR_CLICK_NOT_FOUND = -1  # OCR
    AREA_NO_CONFIG = -2  # See code.


class FindAreaResultEnum(Enum):

    TRUE = 1  # See code.
    FALSE = 0  # See code.
    AREA_NO_CONFIG = -2  # See code.


def find_area(
    ctx: OneDragonContext,
    screen: MatLike,
    screen_name: str,
    area_name: str,
    crop_first: bool = True,
) -> FindAreaResultEnum:
    """
    Args:
        ctx: 
        screen: 
        screen_name: 
        area_name: 
        crop_first:  

    Returns:
        bool:
    """
    area: ScreenArea = ctx.screen_loader.get_area(screen_name, area_name)
    return find_area_in_screen(ctx, screen, area, crop_first)


def find_area_binary(
    ctx: OneDragonContext,
    screen: MatLike,
    screen_name: str,
    area_name: str,
    binary_threshold: int = 127,
    crop_first: bool = True,
) -> FindAreaResultEnum:
    """
    Find area in game screenshot using binary image

    Args:
        ctx: context
        screen: game screenshot
        screen_name: screen name
        area_name: area name
        binary_threshold: binary threshold, default 127
        crop_first: whether to crop first before recognition when passing area

    Returns:
        FindAreaResultEnum: whether the specified area can be matched
    """
    area: ScreenArea = ctx.screen_loader.get_area(screen_name, area_name)
    return find_area_in_screen_binary(ctx, screen, area, binary_threshold, crop_first)


def find_area_in_screen_binary(
    ctx: OneDragonContext,
    screen: MatLike,
    area: ScreenArea,
    binary_threshold: int = 127,
    crop_first: bool = True,
) -> FindAreaResultEnum:
    """
    Find area in screenshot using binary image

    Args:
        ctx: context
        screen: game screenshot
        area: area
        binary_threshold: binary threshold, default 127
        crop_first: whether to crop first before recognition when passing area

    Returns:
        FindAreaResultEnum: whether the specified area can be matched
    """
    if area is None:
        return FindAreaResultEnum.AREA_NO_CONFIG

    # See code.
    binary_screen = cv2_utils.to_binary(screen, threshold=binary_threshold)

    find: bool = False
    if area.is_text_area:
        ocr_result_list = ctx.ocr_service.get_ocr_result_list(
            image=binary_screen,
            rect=area.rect,
            color_range=area.color_range,
            crop_first=crop_first,
        )

        for ocr_result in ocr_result_list:
            if str_utils.find_by_lcs(ocr_text(area.text), ocr_result.data, percent=area.lcs_percent):
                find = True
                break
    elif area.is_template_area:
        # See code.
        rect = area.rect

        # See code.
        mrl = ctx.tm.crop_and_match_template_binary(
            binary_screen,
            rect,
            area.template_sub_dir,
            area.template_id,
            threshold=area.template_match_threshold,
            binary_threshold=binary_threshold,
        )
        find = mrl.max is not None

    return FindAreaResultEnum.TRUE if find else FindAreaResultEnum.FALSE


def find_area_in_screen(
    ctx: OneDragonContext,
    screen: MatLike,
    area: ScreenArea,
    crop_first: bool = True,
) -> FindAreaResultEnum:
    """
    Args:
        ctx: 
        screen: 
        area: 
        crop_first:  

    Returns:
        bool:
    """
    if area is None:
        return FindAreaResultEnum.AREA_NO_CONFIG

    find: bool = False
    if area.is_text_area:
        ocr_result_list = ctx.ocr_service.get_ocr_result_list(
            image=screen,
            rect=area.rect,
            color_range=area.color_range,
            crop_first=crop_first,
        )

        for ocr_result in ocr_result_list:
            if str_utils.find_by_lcs(ocr_text(area.text), ocr_result.data, percent=area.lcs_percent):
                find = True
                break
    elif area.is_template_area:
        rect = area.rect

        mrl = ctx.tm.crop_and_match_template(screen, rect, area.template_sub_dir, area.template_id,
                                             threshold=area.template_match_threshold)
        find = mrl.max is not None

    return FindAreaResultEnum.TRUE if find else FindAreaResultEnum.FALSE


def find_template_coord_in_area(
    ctx: OneDragonContext,
    screen: MatLike,
    screen_name: str,
    area_name: str,
) -> MatchResult | None:
    """
    Perform template matching in the specified area, return absolute coordinates of match

    Args:
        ctx: context
        screen: game screenshot
        screen_name: screen name
        area_name: area name

    Returns:
        MatchResult | None: match result (including absolute coordinates), or None if not matched
    """
    area: ScreenArea = ctx.screen_loader.get_area(screen_name, area_name)
    if area is None or not area.is_template_area:
        return None

    # See code.
    mrl = ctx.tm.crop_and_match_template(
        screen,
        area.rect,
        area.template_sub_dir,
        area.template_id,
        threshold=area.template_match_threshold,
        only_best=True,
    )

    if mrl.max is None:
        return None

    # See code.
    result = MatchResult(
        mrl.max.confidence,
        mrl.max.x + area.rect.x1,
        mrl.max.y + area.rect.y1,
        mrl.max.w,
        mrl.max.h
    )

    return result


def find_and_click_area(
    ctx: OneDragonContext,
    screen: MatLike,
    screen_name: str,
    area_name: str,
    crop_first: bool = True,
    center_x: bool = False,
) -> OcrClickResultEnum:
    """
    Args:
        ctx: 
        screen: 
        screen_name: 
        area_name: 
        crop_first:  
        center_x:  x 

    Returns:
        OcrClickResultEnum:
    """
    area: ScreenArea = ctx.screen_loader.get_area(screen_name, area_name)
    if area is None:
        return OcrClickResultEnum.AREA_NO_CONFIG
    if area.is_text_area:
        ocr_result_list = ctx.ocr_service.get_ocr_result_list(
            image=screen,
            rect=area.rect,
            color_range=area.color_range,
            crop_first=crop_first,
        )

        for ocr_result in ocr_result_list:
            if str_utils.find_by_lcs(ocr_text(area.text), ocr_result.data, percent=area.lcs_percent):
                if ctx.controller.click(ocr_result.center, pc_alt=area.pc_alt, gamepad_key=area.gamepad_key):
                    return OcrClickResultEnum.OCR_CLICK_SUCCESS
                else:
                    return OcrClickResultEnum.OCR_CLICK_FAIL

        return OcrClickResultEnum.OCR_CLICK_NOT_FOUND
    elif area.is_template_area:
        rect = area.rect

        mrl = ctx.tm.crop_and_match_template(screen, rect, area.template_sub_dir, area.template_id,
                                             threshold=area.template_match_threshold)
        if mrl.max is None:
            return OcrClickResultEnum.OCR_CLICK_NOT_FOUND

        matched_center = mrl.max.center + rect.left_top
        to_click = Point(ctx.controller.center_point.x, matched_center.y) if center_x else matched_center

        if ctx.controller.click(to_click, pc_alt=area.pc_alt, gamepad_key=area.gamepad_key):
            return OcrClickResultEnum.OCR_CLICK_SUCCESS
        else:
            return OcrClickResultEnum.OCR_CLICK_FAIL
    else:
        ctx.controller.click(area.center, pc_alt=area.pc_alt, gamepad_key=area.gamepad_key)
        return OcrClickResultEnum.OCR_CLICK_SUCCESS


def scroll_area(
    ctx: OneDragonContext,
    area: ScreenArea,
    direction: str = 'down',
    start_ratio: float = 0.9,
    end_ratio: float = 0.1,
) -> None:
    """
    Scroll screen within specified area

    Args:
        ctx: context
        area: area
        direction: scroll direction, 'down' means scroll down (swipe from bottom to top), 'up' means scroll up (swipe from top to bottom)
        start_ratio: start position ratio (from top). Default 0.9, i.e., 10% from the bottom of the area
        end_ratio: end position ratio (from top). Default 0.1, i.e., 10% from the top of the area
    """
    rect = area.rect
    height = rect.height

    # “”， start/end
    start_ratio = max(0.0, min(1.0, start_ratio))
    end_ratio = max(0.0, min(1.0, end_ratio))
    y_start = rect.y1 + int(height * start_ratio)
    y_end = rect.y1 + int(height * end_ratio)

    if direction == 'up':
        # ：
        start = Point(rect.center.x, y_end)
        end = Point(rect.center.x, y_start)
    else:
        # ：
        start = Point(rect.center.x, y_start)
        end = Point(rect.center.x, y_end)

    # start/end “”
    if start.y == end.y:
        if start.y >= rect.center.y:
            end = Point(end.x, max(rect.y1 + 1, end.y - 1))
        else:
            end = Point(end.x, min(rect.y2 - 1, end.y + 1))

    ctx.controller.drag_to(start=start, end=end)


def get_match_screen_name(
    ctx: OneDragonContext,
    screen: MatLike,
    screen_name_list: list[str] | None = None,
    crop_first: bool = True,
) -> str | None:
    """
    Args:
        ctx: 
        screen: 
        screen_name_list:   
        crop_first:  

    Returns:
        str | None:
    """
    if screen_name_list is not None:
        for screen_info in ctx.screen_loader.screen_info_list:
            if screen_info.screen_name not in screen_name_list:
                continue
            if is_target_screen(ctx, screen, screen_info=screen_info, crop_first=crop_first):
                return screen_info.screen_name
    elif ctx.screen_loader.current_screen_name is not None or ctx.screen_loader.last_screen_name is not None:
        return get_match_screen_name_from_last(ctx, screen, crop_first=crop_first)
    else:
        for screen_info in ctx.screen_loader.active_screen_info_list:
            if is_target_screen(ctx, screen, screen_info=screen_info, crop_first=crop_first):
                return screen_info.screen_name

    return None


def get_match_screen_name_from_last(
    ctx: OneDragonContext,
    screen: MatLike,
    crop_first: bool = True,
) -> str | None:
    """
    Args:
        ctx: 
        screen: 
        crop_first:  

    Returns:
        str | None:
    """
    active_names = ctx.screen_loader.active_screen_names  # set or None

    bfs_list = []

    if ctx.screen_loader.current_screen_name is not None:  # See code.
        bfs_list.append(ctx.screen_loader.current_screen_name)
    if ctx.screen_loader.last_screen_name is not None:
        bfs_list.append(ctx.screen_loader.last_screen_name)

    if len(bfs_list) == 0:
        return None

    bfs_idx = 0
    while bfs_idx < len(bfs_list):
        current_screen_name = bfs_list[bfs_idx]
        bfs_idx += 1

        # scope   screen （）
        if active_names is not None and current_screen_name not in active_names:
            screen_info = ctx.screen_loader.screen_info_map.get(current_screen_name)
            if screen_info is not None:
                for area in screen_info.area_list:
                    if area.goto_list is None or len(area.goto_list) == 0:
                        continue
                    for goto_screen in area.goto_list:
                        if goto_screen not in bfs_list:
                            bfs_list.append(goto_screen)
            continue

        if is_target_screen(ctx, screen, screen_name=current_screen_name, crop_first=crop_first):
            return current_screen_name

        screen_info = ctx.screen_loader.get_screen(current_screen_name)
        if screen_info is None:
            continue
        for area in screen_info.area_list:
            if area.goto_list is None or len(area.goto_list) == 0:
                continue
            for goto_screen in area.goto_list:
                if goto_screen not in bfs_list:
                    bfs_list.append(goto_screen)

    # See code.
    for screen_info in ctx.screen_loader.active_screen_info_list:
        if screen_info.screen_name in bfs_list:
            continue
        if is_target_screen(ctx, screen, screen_info=screen_info, crop_first=crop_first):
            return screen_info.screen_name

    return None

def is_target_screen(
    ctx: OneDragonContext,
    screen: MatLike,
    screen_name: str | None = None,
    screen_info: ScreenInfo | None = None,
    crop_first: bool = True,
) -> bool:
    """
    Args:
        ctx: 
        screen: 
        screen_name: 
        screen_info:  
        crop_first:  

    Returns:
        bool:
    """
    if screen_info is None:
        if screen_name is None:
            return False
        screen_info = ctx.screen_loader.get_screen(screen_name)
        if screen_info is None:
            return False

    existed_id_mark: bool = False
    fit_id_mark: bool = True
    for screen_area in screen_info.area_list:
        if not screen_area.id_mark:
            continue
        existed_id_mark = True

        if find_area_in_screen(ctx, screen, screen_area, crop_first) != FindAreaResultEnum.TRUE:
            fit_id_mark = False
            break

    return existed_id_mark and fit_id_mark


def find_by_ocr(
    ctx: OneDragonContext,
    screen: MatLike,
    target_cn: str,
    area: ScreenArea | None = None,
    lcs_percent: float = 0.5,
    color_range: list[list[int]] | None = None,
    crop_first: bool = True,
) -> bool:
    """
    Args:
        ctx: 
        screen: 
        target_cn: 
        area: 
        lcs_percent: 
        color_range: 
        crop_first:  

    Returns:
        bool:
    """
    if lcs_percent is None:
        lcs_percent = area.lcs_percent

    if color_range is None and area is not None:
        color_range = area.color_range
    ocr_result_list = ctx.ocr_service.get_ocr_result_list(
        image=screen,
        rect=area.rect if area is not None else None,
        color_range=color_range,
        crop_first=crop_first,
    )

    to_click: Point | None = None
    for ocr_result in ocr_result_list:
        if str_utils.find_by_lcs(ocr_text(target_cn), ocr_result.data, percent=lcs_percent):
            to_click = ocr_result.center
            break

    return to_click is not None

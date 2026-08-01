import base64
import math
import os
from typing import Union, List, Optional, Tuple

import cv2
import numpy as np
from cv2.typing import MatLike

from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.matcher.match_result import MatchResultList, MatchResult
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log

feature_detector = cv2.SIFT_create()


def read_image(file_path: str) -> Optional[MatLike]:
    """
    :param file_path: 
    :return:
    """
    if not os.path.exists(file_path):
        return None
    file_type = get_image_file_type(file_path)

    # BGR
    if file_type == 'webp':
        image = cv2.imread(file_path, cv2.IMREAD_COLOR)
    else:
        image = cv2.imread(file_path, cv2.IMREAD_UNCHANGED)

    if image.ndim == 2:
        return image
    elif image.ndim == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    elif image.ndim == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2RGB)
    else:
        return image


def save_image(img: MatLike, file_path: str) -> None:
    """
    :param img: RBG
    :param file_path:
    """
    if img.ndim == 3:
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

    file_type = get_image_file_type(file_path)
    if file_type == 'webp':  # See code.
        cv2.imwrite(file_path, img, [cv2.IMWRITE_WEBP_QUALITY, 100])
    else:
        cv2.imwrite(file_path, img)


def get_image_file_type(file_path: str) -> str:
    """
    Args:
        file_path: 

    Returns:
        str:
    """
    return os.path.splitext(file_path)[1][1:]


def show_image(
        img: MatLike,
        rects: Union[MatchResult, MatchResultList, list[Rect]] = None,
        win_name: str = 'DEBUG',
        wait: Optional[int] = None,
        destroy_after: bool = False,
        max_width: int | None = None,
        max_height: int | None = None,
):
    """
    Display an image.
    Args:
        img: Image
        rects: Boxes to draw
        win_name: Window name to display the image
        wait: Seconds to wait for key press; 0 = wait forever
        destroy_after: Destroy window after display
        max_width: Maximum display width; scale down if image width exceeds this
        max_height: Maximum display height; scale down if image height exceeds this

    Returns:
    """

    """
    显示一张图片
    :param img: 图片
    :param rects: 需要画出来的框
    :param win_name:
    :param wait: 显示后等待按键的秒数
    :param destroy_after: 显示后销毁窗口
    :return:
    """
    to_show = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

    if rects is not None:
        if type(rects) == MatchResult:
            cv2.rectangle(to_show, (rects.x, rects.y), (rects.x + rects.w, rects.y + rects.h), (255, 0, 0), 1)
        elif type(rects) == MatchResultList:
            for i in rects:
                cv2.rectangle(to_show, (i.x, i.y), (i.x + i.w, i.y + i.h), (255, 0, 0), 1)
        elif isinstance(rects, list):
            for rect in rects:
                if isinstance(rect, MatchResult):
                    cv2.rectangle(to_show, (rect.x, rect.y), (rect.x + rect.w, rect.y + rect.h), (255, 0, 0), 1)
                elif type(rect) == Rect:
                    cv2.rectangle(to_show, (rect.x1, rect.y1), (rect.x2, rect.y2), (255, 0, 0), 1)

    if max_width is not None and to_show.shape[1] > max_width:
        scale = max_width / to_show.shape[1]
        to_show = cv2.resize(to_show, (int(to_show.shape[1] * scale), int(to_show.shape[0] * scale)))
    if max_height is not None and to_show.shape[0] > max_height:
        scale = max_height / to_show.shape[0]
        to_show = cv2.resize(to_show, (int(to_show.shape[1] * scale), int(to_show.shape[0] * scale)))

    cv2.imshow(win_name, to_show)
    if wait is not None:
        cv2.waitKey(wait)
    if destroy_after:
        cv2.destroyWindow(win_name)


def image_rotate(img: MatLike, angle: float, show_result: bool = False):
    """
    :param img: 
    :param angle: 
    :param show_result: 
    :return:
    """
    height, width = img.shape[:2]
    center = (width // 2, height // 2)

    # See code.
    rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)

    # See code.
    rotated_image = cv2.warpAffine(img, rotation_matrix, (width, height))

    if show_result:
        cv2.imshow('Result', rotated_image)

    return rotated_image


def mark_area_as_color(image: MatLike, pos: List, color, new_image: bool = False):
    """
    Mark an area of the image with color and return a new image.
    :param image: Original image
    :param pos: Area coordinates; for rectangle pass [x,y,w,h], for circle pass [x,y,r]; other array lengths are ignored
    :param new_image: Whether to return a new image
    :param color: Color
    :return: New image
    """
    to_paint = image.copy() if new_image else image
    if not type(pos) is np.ndarray:
        pos = np.array([pos])
    for p in pos:
        if len(p) == 4:
            x, y, w, h = p[0], p[1], p[2], p[3]
            cv2.rectangle(to_paint, pt1=(x, y), pt2=(x + w, y + h), color=color, thickness=-1)
        if len(p) == 3:
            x, y, r = p[0], p[1], p[2]
            cv2.circle(to_paint, (x, y), r, color, -1)
    return to_paint


def match_template(source: MatLike, template: MatLike, threshold,
                   mask: np.ndarray | None = None, only_best: bool = True,
                   ignore_inf: bool = False) -> MatchResultList:
    """
    :param source: 
    :param template: 
    :param threshold: 
    :param mask: 
    :param only_best: 
    :param ignore_inf: 
    :return:
    """
    tx, ty = template.shape[1], template.shape[0]
    # See code.
    # show_image(source, win_name='source')
    # show_image(template, win_name='template')
    # show_image(mask, win_name='mask', wait=1)
    result = cv2.matchTemplate(source, template, cv2.TM_CCOEFF_NORMED, mask=mask)

    match_result_list = MatchResultList(only_best=only_best)
    filtered_locations = np.where(np.logical_and(
        result >= threshold,
        np.isfinite(result) if ignore_inf else np.ones_like(result))
    )  # See code.

    # ，
    for pt in zip(*filtered_locations[::-1]):
        confidence = result[pt[1], pt[0]]  # See code.
        match_result_list.append(MatchResult(confidence, pt[0], pt[1], tx, ty))

    return match_result_list


def concat_vertically(img: MatLike, next_img: MatLike, decision_height: int = 150):
    """
    Concatenate images vertically.
    Assumes two images are obtained by vertical scrolling, i.e., same width, partial overlap.
    :param img: Image
    :param next_img: Next image
    :param decision_height: Height of the second image used to determine overlap
    :return:
    """
    # See code.
    for threshold in range(95, 70, -5):
        for dh in range(decision_height, next_img.shape[0] // 2, 10):
            cy = next_img.shape[0] // 2
            next_part = next_img[:-dh, :]
            r = match_template(img, next_part, threshold / 100.0).max
            if r is None:
                continue
            h, w, _ = img.shape
            overlap_h = h - r.y
            extra_part = next_img[overlap_h+1:, :]
            # See code.
            return cv2.vconcat([img, extra_part])
    raise Exception('拼接图片失败')


def concat_horizontally(img: MatLike, next_img: MatLike, decision_width: int = 200):
    """
    Concatenate images horizontally.
    Assumes two images are obtained by horizontal scrolling, i.e., same height, partial overlap.
    :param img: Image
    :param next_img: Next image
    :param decision_width: Width of the second image used to determine overlap
    :return:
    """
    # See code.
    cx = next_img.shape[1] // 2
    next_part = next_img[:, cx - decision_width:cx + decision_width]
    result = match_template(img, next_part, 0.8)
    # See code.
    r = result.max
    h, w, _ = img.shape
    overlap_w = w - r.x + cx - decision_width
    extra_part = next_img[:, overlap_w+1:]
    # See code.
    return cv2.hconcat([img, extra_part])


def concat_horizontally_2(img: MatLike, next_img: MatLike, decision_width: int = 200) -> MatLike:
    """
    Concatenate images horizontally. The two images may have slightly different heights, but widths should be the same.
    :param img: Image
    :param next_img: Next image
    :param decision_width: Width of the second image used to determine overlap
    :return:
    """
    if img.shape == next_img.shape:  # See code.
        return concat_horizontally(img, next_img, decision_width)

    part_1 = img[50:-50, decision_width:]  # See code.
    result = match_template(next_img, part_1, 0.8).max

    if result is None:
        return None

    height_1 = result.y + part_1.shape[0] + 50
    width_1 = result

    # See code.
    cx = next_img.shape[1] // 2
    next_part = next_img[:, cx - decision_width:cx + decision_width]

    # See code.
    r = result.max
    h, w, _ = img.shape
    overlap_w = w - r.x + cx - decision_width
    extra_part = next_img[:, overlap_w+1:]
    # See code.
    return cv2.hconcat([img, extra_part])


def is_same_image(i1: MatLike, i2: MatLike, threshold: float = 1) -> bool:
    """
    :param i1: 1
    :param i2: 2
    :param threshold: 
    :return:
    """
    if i1.shape != i2.shape:
        return False
    return np.mean((i1 - i2) ** 2) < threshold


def color_similarity_2d(image, color):
    """
    Same tolerance as PhotoShop magic wand function, color difference = abs(max(RGB difference)) + abs(min(RGB difference))
    Thanks to https://github.com/LmeSzinc/StarRailCopilot/wiki/MinimapTracking
    :param image:
    :param color:
    :return:
    """
    r, g, b = cv2.split(cv2.subtract(image, (*color, 0)))
    positive = cv2.max(cv2.max(r, g), b)
    r, g, b = cv2.split(cv2.subtract((*color, 0), image))
    negative = cv2.max(cv2.max(r, g), b)
    return cv2.subtract(255, cv2.add(positive, negative))


def show_overlap(
        source, template, x, y, template_scale: float = 1,
        win_name: str = 'DEBUG', wait: int = 1,
        max_width: int | None = None,
        max_height: int | None = None,
        template_mask: MatLike | None = None,
):
    to_show_source = source.copy()

    if template_scale != 1:
        # See code.
        scaled_width = int(template.shape[1] * template_scale)
        scaled_height = int(template.shape[0] * template_scale)

        # See code.
        to_show_template = cv2.resize(template, (scaled_width, scaled_height))
    else:
        to_show_template = template

    source_overlap_template(to_show_source, to_show_template, x, y, copy_img=False, template_mask=template_mask)
    show_image(to_show_source, win_name=win_name, wait=wait,
               max_width=max_width,
               max_height=max_height,)


def feature_detect_and_compute(img: MatLike, mask: Optional[MatLike] = None):
    return feature_detector.detectAndCompute(img, mask=mask)


def feature_keypoints_to_np(keypoints):
    return np.array([(kp.pt[0], kp.pt[1], kp.size, kp.angle, kp.response, kp.octave, kp.class_id) for kp in keypoints])


def feature_keypoints_from_np(np_arr):
    return np.array([cv2.KeyPoint(x=kp[0], y=kp[1], size=kp[2], angle=kp[3],
                                  response=kp[4], octave=int(kp[5]), class_id=int(kp[6])) for kp in np_arr])


def feature_match(source_kp, source_desc, template_kp, template_desc,
                  source_mask: Optional[MatLike] = None):
    if len(source_kp) == 0 or len(template_kp) == 0:
        return None, None, None, None

    # feature_matcher = cv2.FlannBasedMatcher()
    feature_matcher = cv2.BFMatcher()
    matches = feature_matcher.knnMatch(template_desc, source_desc, k=2)
    # ，
    good_matches = []
    for m, n in matches:
        if m.distance < 0.75 * n.distance:
            good_matches.append(m)

    if len(good_matches) < 4:  # 4 RANSAC
        return good_matches, None, None, None

    # See code.
    template_points = np.float32([template_kp[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)  # See code.
    source_points = np.float32([source_kp[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)  # See code.

    # RANSAC
    _, mask = cv2.findHomography(template_points, source_points, cv2.RANSAC, 5.0, mask=source_mask)
    # See code.
    inlier_indices = np.where(mask.ravel() == 1)[0]
    if len(inlier_indices) == 0:  # mask  good_matches
        return good_matches, None, None, None

    # See code.
    best_match = None
    for i in range(len(good_matches)):
        if mask[i] == 1 and (best_match is None or good_matches[i].distance < best_match.distance):
            best_match = good_matches[i]

    query_point = source_kp[best_match.trainIdx].pt  # (x, y)
    train_point = template_kp[best_match.queryIdx].pt  # (x, y)

    # See code.
    query_scale = source_kp[best_match.trainIdx].size
    train_scale = template_kp[best_match.queryIdx].size
    template_scale = query_scale / train_scale

    # See code.
    offset_x = query_point[0] - train_point[0] * template_scale
    offset_y = query_point[1] - train_point[1] * template_scale

    return good_matches, offset_x, offset_y, template_scale


def feature_match_for_one(source_kp, source_desc, template_kp, template_desc,
                          template_width: int, template_height: int,
                          source_mask: Optional[MatLike] = None,
                          knn_distance_percent: float = 0.7) -> Optional[MatchResult]:
    """
    :param source_kp: 
    :param source_desc: 
    :param template_kp: 
    :param template_desc: 
    :param template_width: 
    :param template_height: 
    :param source_mask: 
    :param knn_distance_percent: 
    :return:
    """
    if len(source_kp) == 0 or len(template_kp) == 0:
        return None

    # feature_matcher = cv2.FlannBasedMatcher()
    feature_matcher = cv2.BFMatcher()
    matches = feature_matcher.knnMatch(template_desc, source_desc, k=2)
    # ，
    good_matches = []
    for t in matches:
        if len(t) < 2:  # match
            return None
        m, n = t
        if m.distance < knn_distance_percent * n.distance:
            good_matches.append(m)

    if len(good_matches) < 4:  # 4 RANSAC
        return None

    # See code.
    template_points = np.float32([template_kp[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)  # See code.
    source_points = np.float32([source_kp[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)  # See code.

    # RANSAC
    homography_matrix, mask = cv2.findHomography(template_points, source_points, cv2.RANSAC, 5.0, mask=source_mask)
    # See code.
    inlier_indices = np.where(mask.ravel() == 1)[0]
    if len(inlier_indices) == 0:  # mask  good_matches
        return None

    # See code.
    best_match = None
    for i in range(len(good_matches)):
        if mask[i] == 1 and (best_match is None or good_matches[i].distance < best_match.distance):
            best_match = good_matches[i]

    query_point = source_kp[best_match.trainIdx].pt  # (x, y)
    train_point = template_kp[best_match.queryIdx].pt  # (x, y)

    # See code.
    query_scale = source_kp[best_match.trainIdx].size
    train_scale = template_kp[best_match.queryIdx].size
    template_scale = query_scale / train_scale

    # See code.
    offset_x = query_point[0] - train_point[0] * template_scale
    offset_y = query_point[1] - train_point[1] * template_scale

    scaled_width = int(template_width * template_scale)
    scaled_height = int(template_height * template_scale)

    # See code.
    # 1.  - RANSACgood_matches
    inlier_ratio = len(inlier_indices) / len(good_matches)
    # 2.  - ，0
    distance_factor = 1.0 / (1.0 + best_match.distance / 100.0) if best_match.distance > 0 else 1.0
    # 3.  -
    inlier_count_factor = min(1.0, len(inlier_indices) / 10.0)

    confidence = (
        0.4 * inlier_ratio +
        0.4 * distance_factor +
        0.2 * inlier_count_factor
    )
    confidence = np.clip(confidence, 0.0, 1.0)

    return MatchResult(confidence, offset_x, offset_y, scaled_width, scaled_height, template_scale)


def feature_match_for_multi(
        source_kp, source_desc, template_kp, template_desc,
        template_width: int, template_height: int,
        source_mask: Optional[MatLike] = None,
        knn_distance_percent: float = 0.7) -> MatchResultList:
    """

    :param source_kp:
    :param source_desc:
    :param template_kp:
    :param template_desc:
    :param template_width:
    :param template_height:
    :param source_mask:
    :param knn_distance_percent:
    :return:
    """
    match_result_list = MatchResultList(only_best=False)

    if len(source_kp) == 0 or len(template_kp) == 0:
        return match_result_list

    # feature_matcher = cv2.FlannBasedMatcher()
    feature_matcher = cv2.BFMatcher()
    matches = feature_matcher.knnMatch(template_desc, source_desc, k=3)
    # ，
    good_matches = []
    for m, n, p in matches:
        if m.distance < knn_distance_percent * n.distance and m.distance < knn_distance_percent * p.distance:
            good_matches.append(m)

    if len(good_matches) < 4:  # 4 RANSAC
        return match_result_list

    # See code.
    template_points = np.float32([template_kp[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)  # See code.
    source_points = np.float32([source_kp[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)  # See code.

    # RANSAC
    M, mask = cv2.findHomography(template_points, source_points, cv2.RANSAC, 5.0, mask=source_mask)
    # See code.
    inlier_indices = np.where(mask.ravel() == 1)[0]
    if len(inlier_indices) == 0:  # mask  good_matches
        return match_result_list

    for i in range(len(good_matches)):
        if mask[i] == 1:
            match = good_matches[i]

            query_point = source_kp[match.trainIdx].pt  # (x, y)
            train_point = template_kp[match.queryIdx].pt  # (x, y)

            # See code.
            query_scale = source_kp[match.trainIdx].size
            train_scale = template_kp[match.queryIdx].size
            template_scale = query_scale / train_scale

            # See code.
            offset_x = query_point[0] - train_point[0] * template_scale
            offset_y = query_point[1] - train_point[1] * template_scale

            # See code.
            scaled_width = template_width * template_scale
            scaled_height = template_height * template_scale

            match_result_list.append(MatchResult(1, offset_x, offset_y, scaled_width, scaled_height))


    return match_result_list


def connection_erase(
        mask: MatLike,
        threshold: int = 50,
        erase_white: bool = True,
        connectivity: int = 8
) -> MatLike:
    """
    :param mask:  
    :param threshold:  
    :param erase_white: 
    :param connectivity:  4 or 8
    :return:
    """
    to_check_connection = mask if erase_white else cv2.bitwise_not(mask)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(to_check_connection, connectivity=connectivity)
    large_components = []
    for label in range(1, num_labels):
        if stats[label, cv2.CC_STAT_AREA] < threshold:
            large_components.append(label)

    result = mask.copy()
    for label in large_components:
        result[labels == label] = 0 if erase_white else 255

    return result


def crop_image(img, rect: Rect = None, copy: bool = False) -> Tuple[MatLike, Optional[Rect]]:
    """
    :param img: 
    :param rect:  (x1, y1, x2, y2)
    :param copy: 
    :return:
    """
    if rect is None:
        return (img.copy() if copy else img), None

    x1, y1, x2, y2 = rect.x1, rect.y1, rect.x2, rect.y2
    if x1 < 0:
        x1 = 0
    if x2 > img.shape[1]:
        x2 = img.shape[1]
    if y1 < 0:
        y1 = 0
    if y2 > img.shape[0]:
        y2 = img.shape[0]

    x1, y1 = int(x1), int(y1)
    x2, y2 = int(x2), int(y2)
    crop = img[y1: y2, x1: x2]
    return (crop.copy() if copy else crop), Rect(x1, y1, x2, y2)


def crop_image_only(img, rect: Rect = None, copy: bool = False) -> MatLike:
    """
    :param img: 
    :param rect:  (x1, y1, x2, y2)
    :param copy: 
    :return:
    """
    return crop_image(img, rect=rect, copy=copy)[0]


def dilate(img, k):
    """
    :param img:
    :param k:
    :return:
    """
    if k == 0:
        return img
    kernel = np.ones((k, k), np.uint8)
    return cv2.dilate(src=img, kernel=kernel, iterations=1)


def convert_to_standard(origin, mask, width: int = 51, height: int = 51, bg_color=None):
    """
    :param origin:
    :param mask:
    :param width: 
    :param height: 
    :param bg_color: 
    :return:
    """
    final_mask = np.zeros((height, width), dtype=np.uint8)
    bw = np.where(mask == 255)
    if len(bw[0]) == 0:  # See code.
        cx = mask.shape[1] // 2
        cy = mask.shape[0] // 2
        min_x, min_y = 0, 0
        max_x, max_y = mask.shape[1], mask.shape[0]
    else:
        white_pixel_coordinates = list(zip(bw[1], bw[0]))

        # See code.
        max_x = max(white_pixel_coordinates, key=lambda i: i[0])[0]
        max_y = max(white_pixel_coordinates, key=lambda i: i[1])[1]

        min_x = min(white_pixel_coordinates, key=lambda i: i[0])[0]
        min_y = min(white_pixel_coordinates, key=lambda i: i[1])[1]

        # why
        if max_x < mask.shape[1]:
            max_x += min(5, mask.shape[1] - max_x)
        if max_y < mask.shape[0]:
            max_y += min(5, mask.shape[0] - max_y)
        if min_x > 0:
            min_x -= min(5, min_x)
        if min_y > 0:
            min_y -= min(5, min_y)

        cx = (min_x + max_x) // 2
        cy = (min_y + max_y) // 2

    x1, y1 = cx - min_x, cy - min_y
    x2, y2 = max_x - cx, max_y - cy

    ccx = width // 2
    ccy = height // 2

    # See code.
    final_mask[ccy-y1:ccy+y2, ccx-x1:ccx+x2] = mask[min_y:max_y, min_x:max_x]

    if len(origin.shape) > 2:
        final_origin = np.zeros((height, width, 3), dtype=np.uint8)
        final_origin[ccy-y1:ccy+y2, ccx-x1:ccx+x2, :] = origin[min_y:max_y, min_x:max_x, :]
    else:
        final_origin = np.zeros((height, width), dtype=np.uint8)
        final_origin[ccy - y1:ccy + y2, ccx - x1:ccx + x2] = origin[min_y:max_y, min_x:max_x]
    final_origin = cv2.bitwise_and(final_origin, final_origin, mask=final_mask)

    if bg_color is not None:  # See code.
        final_origin[np.where(final_mask == 0)] = bg_color

    return final_origin, final_mask


def source_overlap_template(source, template, x, y, copy_img: bool = False, template_mask: MatLike | None = None):
    """
    :param source: 
    :param template:  
    :param x: 
    :param y: 
    :param copy_img: 
    :param template_mask: 
    :return:
    """
    to_overlap_source = source.copy() if copy_img else source
    if template_mask is None:
        template_mask = np.full_like(template, 255, dtype=np.uint8)

    rect1, rect2 = get_overlap_rect(source, template, x, y)
    sx_start, sy_start, sx_end, sy_end = rect1
    tx_start, ty_start, tx_end, ty_end = rect2

    # (ROI)
    source_roi = to_overlap_source[sy_start:sy_end, sx_start:sx_end]
    template_roi = template[ty_start:ty_end, tx_start:tx_end]
    template_mask_roi = template_mask[ty_start:ty_end, tx_start:tx_end]

    mask_condition = template_mask_roi > 0

    # ， True  ROI。
    # NumPy 。
    source_roi[mask_condition] = template_roi[mask_condition]

    return to_overlap_source


def get_overlap_rect(source, template, x, y):
    """
    :param source: 
    :param template:  
    :param x: 
    :param y: 
    :return:
    """
    # See code.
    overlay_height, overlay_width = template.shape[:2]

    # See code.
    sx_start = int(x)
    sy_start = int(y)
    sx_end = sx_start + overlay_width
    sy_end = sy_start + overlay_height

    # See code.
    tx_start = 0
    ty_start = 0
    tx_end = overlay_width
    ty_end = overlay_height

    # See code.
    if sx_start < 0:
        tx_start -= sx_start
        sx_start -= sx_start
    if sx_end > source.shape[1]:
        tx_end -= sx_end - source.shape[1]
        sx_end -= sx_end - source.shape[1]

    if sy_start < 0:
        ty_start -= sy_start
        sy_start -= sy_start
    if sy_end > source.shape[0]:
        ty_end -= sy_end - source.shape[0]
        sy_end -= sy_end - source.shape[0]

    return (sx_start, sy_start, sx_end, sy_end), (tx_start, ty_start, tx_end, ty_end)


def get_four_corner(bw):
    """
    :param bw: 
    :return:
    """
    white = np.where(bw == 255)
    if np.sum(bw == 255) == 0:
        return None, None, None, None
    left = (white[1][np.argmin(white[1])], white[0][np.argmin(white[1])])
    right = (white[1][np.argmax(white[1])], white[0][np.argmax(white[1])])
    top = (white[1][np.argmin(white[0])], white[0][np.argmin(white[0])])
    bottom = (white[1][np.argmax(white[0])], white[0][np.argmax(white[0])])
    return left, right, top, bottom


def scale_image(img: Optional[MatLike] = None, scale: Optional[float] = None, copy: bool = True) -> Optional[MatLike]:
    """
    :param img: 
    :param scale: 
    :param copy: 
    :return:
    """
    if img is None:
        return None
    if scale is None or scale == 1:
        return img.copy() if copy else img
    target_size = (int(img.shape[0] * scale), int(img.shape[1] * scale))
    return cv2.resize(img, target_size)


def to_base64(img: MatLike) -> str:
    """
    base64
    :param img:
    :return:
    """
    _, buffer = cv2.imencode('.png', img)
    base64_data = base64.b64encode(buffer)
    return base64_data.decode("utf-8")


def get_white_part(img: MatLike,
                   noise_threshold: Optional[int] = None):
    """
    Get mask of white parts.
    :param img:
    :param noise_threshold: Noise threshold. If provided, removes connected components smaller than this.
    :return:
    """
    return color_in_range(img, lower=[220, 220, 220], upper=[255, 255, 255],
                          noise_threshold=noise_threshold)


def get_black_part(img: MatLike,
                   noise_threshold: Optional[int] = None):
    """
    Get mask of white parts.
    :param img:
    :param noise_threshold: Noise threshold. If provided, removes connected components smaller than this.
    :return:
    """
    return color_in_range(img, lower=[0, 0, 0], upper=[50, 50, 50],
                          noise_threshold=noise_threshold)


def color_in_range(img: MatLike, lower: List[int], upper: List[int],
                   noise_threshold: Optional[int] = None):
    """
    Get mask within color range.
    :param img:
    :param lower: Lower color bound
    :param upper: Upper color bound
    :param noise_threshold: Noise threshold. If provided, removes connected components smaller than this.
    :return:
    """
    lower_color = np.array(lower, dtype=np.uint8)
    upper_color = np.array(upper, dtype=np.uint8)
    part = cv2.inRange(img, lower_color, upper_color)
    if noise_threshold is None:
        return part
    else:
        return connection_erase(part, noise_threshold)


def color_in_hsv_range(
        img: MatLike,
        lower: List[int],
        upper: List[int],
        white_noise_threshold: Optional[int] = None,
        black_noise_threshold: Optional[int] = None,
) -> MatLike:
    """
    Get mask within HSV color range.

    Args:
        img: RGB image
        lower: HSV lower bound (360, 100, 100)
        upper: HSV upper bound (360, 100, 100)
        white_noise_threshold: Noise threshold. If provided, removes white components smaller than this.
        black_noise_threshold: Noise threshold. If provided, removes black components smaller than this.

    Returns:
        Mask
    """
    lower_range = np.array([
        math.floor(lower[0] / 2.0),
        math.floor(lower[1] * 255.0 / 100),
        math.floor(lower[2] * 255.0 / 100),
    ], dtype=np.uint8)
    upper_range = np.array([
        math.ceil(upper[0] / 2.0),
        math.ceil(upper[1] * 255.0 / 100),
        math.ceil(upper[2] * 255.0 / 100),
    ], dtype=np.uint8)
    hsv_img = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    part = cv2.inRange(hsv_img, lower_range, upper_range)

    if white_noise_threshold is not None:
        part = connection_erase(part, white_noise_threshold, erase_white=True)
    if black_noise_threshold is not None:
        part = connection_erase(part, black_noise_threshold, erase_white=False)

    return part


def find_character_avatars(img: MatLike, min_area: int = 800,
                          hsv_lower_bound: Tuple[int, int, int] = (0, 0, 0),
                          hsv_upper_bound: Tuple[int, int, int] = (10, 10, 255)) -> List[Tuple[int, int, int, int]]:
    """
    Find character avatar contours in the image.
    Uses HSV color space filtering and connected component detection to locate avatars.

    :param img: Input image (RGB format)
    :param min_area: Minimum valid area to filter small noise
    :param hsv_lower_bound: HSV lower bound (H, S, V)
    :param hsv_upper_bound: HSV upper bound (H, S, V)
    :return: List of character avatar bounding boxes, each as (x, y, w, h)
    """
    # HSV
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    mask = cv2.inRange(hsv, hsv_lower_bound, hsv_upper_bound)
    binary = cv2.bitwise_not(mask)

    # See code.
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # See code.
    valid_contours = [cnt for cnt in contours if cv2.contourArea(cnt) >= min_area]

    avatar_boxes = []
    for cnt in valid_contours:
        x, y, w, h = cv2.boundingRect(cnt)
        avatar_boxes.append((x, y, w, h))

    return avatar_boxes


def find_character_avatar_center_with_offset(img: MatLike, area_offset: Tuple[int, int] = (0, 0),
                                           click_offset: Tuple[int, int] = (0, 80),
                                           min_area: int = 800,
                                           hsv_lower_bound: Tuple[int, int, int] = (0, 0, 0),
                                           hsv_upper_bound: Tuple[int, int, int] = (10, 10, 255)) -> Optional[Tuple[int, int]]:
    """
    Find the first character avatar and return the click position with offset.

    :param img: Input image (RGB format)
    :param area_offset: Area offset (x, y) to convert relative coordinates to absolute
    :param click_offset: Click offset (x, y) relative to avatar center
    :param min_area: Minimum valid area
    :param hsv_lower_bound: HSV lower bound
    :param hsv_upper_bound: HSV upper bound
    :return: Click position (x, y) or None
    """
    avatar_boxes = find_character_avatars(img, min_area, hsv_lower_bound, hsv_upper_bound)

    if not avatar_boxes:
        return None

    # See code.
    x, y, w, h = avatar_boxes[0]

    # ：
    center_x = x + w // 2 + area_offset[0] + click_offset[0]
    center_y = y + h // 2 + area_offset[1] + click_offset[1]

    return (center_x, center_y)


def filter_by_color(
    image: MatLike,
    mode: str,
    lower_rgb: Optional[Union[List[int], Tuple[int, int, int], np.ndarray]] = None,
    upper_rgb: Optional[Union[List[int], Tuple[int, int, int], np.ndarray]] = None,
    hsv_color: Optional[Union[List[int], Tuple[int, int, int], np.ndarray]] = None,
    hsv_diff: Optional[Union[List[int], Tuple[int, int, int], np.ndarray]] = None
) -> MatLike:
    """
    Filter image by color based on specified mode and color range.
    Correctly handles the circular nature of the H channel in HSV space.
    :param image: Image to filter (RGB format)
    :param mode: Color mode 'rgb' or 'hsv'
    :param lower_rgb: RGB lower bound
    :param upper_rgb: RGB upper bound
    :param hsv_color: HSV base color
    :param hsv_diff: HSV color tolerance
    :return: Binary mask image. White for matching, black for not matching.
    """
    if mode == 'hsv':
        if hsv_color is None or hsv_diff is None:
            return np.full((image.shape[0], image.shape[1]), 0, dtype=np.uint8)

        hsv_image = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)

        _hsv_color = np.array(hsv_color, dtype=np.int32)
        _hsv_diff = np.array(hsv_diff, dtype=np.int32)

        lower_s = np.clip(_hsv_color[1] - _hsv_diff[1], 0, 255)
        upper_s = np.clip(_hsv_color[1] + _hsv_diff[1], 0, 255)
        lower_v = np.clip(_hsv_color[2] - _hsv_diff[2], 0, 255)
        upper_v = np.clip(_hsv_color[2] + _hsv_diff[2], 0, 255)

        lower_h = _hsv_color[0] - _hsv_diff[0]
        upper_h = _hsv_color[0] + _hsv_diff[0]

        if lower_h < 0:
            # H180
            lower1 = np.array([lower_h + 180, lower_s, lower_v], dtype=np.uint8)
            upper1 = np.array([179, upper_s, upper_v], dtype=np.uint8)
            mask1 = cv2.inRange(hsv_image, lower1, upper1)

            lower2 = np.array([0, lower_s, lower_v], dtype=np.uint8)
            upper2 = np.array([upper_h, upper_s, upper_v], dtype=np.uint8)
            mask2 = cv2.inRange(hsv_image, lower2, upper2)

            mask = cv2.bitwise_or(mask1, mask2)
        elif upper_h > 179:
            # H0
            lower1 = np.array([lower_h, lower_s, lower_v], dtype=np.uint8)
            upper1 = np.array([179, upper_s, upper_v], dtype=np.uint8)
            mask1 = cv2.inRange(hsv_image, lower1, upper1)

            lower2 = np.array([0, lower_s, lower_v], dtype=np.uint8)
            upper2 = np.array([upper_h - 180, upper_s, upper_v], dtype=np.uint8)
            mask2 = cv2.inRange(hsv_image, lower2, upper2)

            mask = cv2.bitwise_or(mask1, mask2)
        else:
            # H
            lower = np.array([lower_h, lower_s, lower_v], dtype=np.uint8)
            upper = np.array([upper_h, upper_s, upper_v], dtype=np.uint8)
            mask = cv2.inRange(hsv_image, lower, upper)

        return mask
    elif mode == 'rgb':
        if lower_rgb is None or upper_rgb is None:
            return np.full((image.shape[0], image.shape[1]), 0, dtype=np.uint8)

        # cv2.inRange  np.array
        _lower_rgb = np.array(lower_rgb, dtype=np.uint8)
        _upper_rgb = np.array(upper_rgb, dtype=np.uint8)
        mask = cv2.inRange(image, _lower_rgb, _upper_rgb)
        return mask
    else:
        # ，，mask
        return np.full((image.shape[0], image.shape[1]), 0, dtype=np.uint8)


def get_hsv_range_in_rect(image: MatLike, left: int, top: int, right: int, bottom: int) -> dict:
    """
    Get HSV range of all pixels in a rectangular region.
    :param image: Image in RGB format
    :param left: Left bound of rectangle
    :param top: Top bound of rectangle
    :param right: Right bound of rectangle
    :param bottom: Bottom bound of rectangle
    :return: Dictionary containing HSV center values, differences, and ranges
    """
    if image is None or image.size == 0:
        return None

    # See code.
    height, width = image.shape[:2]
    left = max(0, min(left, width - 1))
    top = max(0, min(top, height - 1))
    right = max(left + 1, min(right, width))
    bottom = max(top + 1, min(bottom, height))

    # See code.
    roi = image[top:bottom, left:right]

    # HSV
    hsv_roi = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV)

    # S、V
    s_min, v_min = np.min(hsv_roi[:, :, 1:], axis=(0, 1))
    s_max, v_max = np.max(hsv_roi[:, :, 1:], axis=(0, 1))

    # H
    h_values = hsv_roi[:, :, 0].flatten()
    h_min = int(np.min(h_values))
    h_max = int(np.max(h_values))

    # ：[min, max]
    linear_length = h_max - h_min

    # ：[max, min]
    circular_length = (180 - h_max) + h_min

    if linear_length <= circular_length:
        # See code.
        h_center = (h_min + h_max) // 2
        h_diff = linear_length // 2
    else:
        # See code.
        # ：max，
        half_circular = circular_length // 2
        h_center = h_max + half_circular
        if h_center >= 180:
            h_center -= 180  # 0-179
        h_diff = half_circular

    # SV
    s_center = int((int(s_min) + int(s_max)) // 2)
    v_center = int((int(v_min) + int(v_max)) // 2)
    s_diff = int(s_max - s_min)
    v_diff = int(v_max - v_min)

    return {
        'center_hsv': (int(h_center), int(s_center), int(v_center)),
        'diff_hsv': (int(h_diff), int(s_diff), int(v_diff))
    }


def get_hsv_range_in_contour(image: MatLike, contour: np.ndarray) -> dict:
    """
    Get HSV range of all pixels in a contour region.
    :param image: Image in RGB format
    :param contour: Contour point set
    :return: Dictionary containing HSV center values, differences, and ranges
    """
    if image is None or image.size == 0 or contour is None or len(contour) == 0:
        return None

    # See code.
    mask = np.zeros(image.shape[:2], dtype=np.uint8)

    # See code.
    cv2.drawContours(mask, [contour], -1, 255, -1)

    # HSV
    hsv_image = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)

    # See code.
    masked_hsv = hsv_image[mask > 0]

    if len(masked_hsv) == 0:
        return None

    # S、V
    s_min, v_min = np.min(masked_hsv[:, 1:], axis=0)
    s_max, v_max = np.max(masked_hsv[:, 1:], axis=0)

    # H
    h_values = masked_hsv[:, 0]
    h_min = int(np.min(h_values))
    h_max = int(np.max(h_values))

    # ：[min, max]
    linear_length = h_max - h_min

    # ：[max, min]
    circular_length = (180 - h_max) + h_min

    if linear_length <= circular_length:
        # See code.
        h_center = (h_min + h_max) // 2
        h_diff = linear_length // 2
    else:
        # See code.
        # ：max，
        half_circular = circular_length // 2
        h_center = h_max + half_circular
        if h_center >= 180:
            h_center -= 180  # 0-179
        h_diff = half_circular

    # SV
    s_center = int((int(s_min) + int(s_max)) // 2)
    v_center = int((int(v_min) + int(v_max)) // 2)
    s_diff = int(s_max - s_min)
    v_diff = int(v_max - v_min)

    return {
        'center_hsv': (int(h_center), int(s_center), int(v_center)),
        'diff_hsv': (int(h_diff), int(s_diff), int(v_diff))
    }


def to_binary(img: MatLike, threshold: int = 127) -> MatLike:
    """
    Convert image to binary image.
    Args:
        img: Input image (can be color or grayscale)
        threshold: Binarization threshold, default 127
    Returns:
        Binary image (single channel, values 0 and 255 only)
    """
    if len(img.shape) == 3:  # See code.
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    else:
        gray = img
    _, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
    return binary


def is_colorful(img: MatLike, saturation_threshold: int = 30, color_ratio_threshold: float = 0.1) -> bool:
    """
    Determine if an image is colorful (not grayscale).

    Criteria for colorful image:
    1. Saturation: Average S channel value in HSV space above threshold
    2. Color ratio: Proportion of pixels with significant saturation above threshold

    Args:
        img: Input image (RGB format)
        saturation_threshold: Saturation threshold, below which is considered unsaturated (grayscale). Default 30
        color_ratio_threshold: Color pixel ratio threshold. Default 0.1 (10%)

    Returns:
        bool: True if colorful, False if near grayscale
    """
    if img is None or img.size == 0:
        return False

    # See code.
    if len(img.shape) != 3 or img.shape[2] != 3:
        return False

    # HSV
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)

    # （S）
    s_channel = hsv[:, :, 1]

    # 1：
    mean_saturation = np.mean(s_channel)

    # 2：
    saturated_pixels = np.sum(s_channel > saturation_threshold)
    total_pixels = s_channel.size
    color_ratio = saturated_pixels / total_pixels

    # ：
    is_colorful = mean_saturation > saturation_threshold and color_ratio > color_ratio_threshold

    return is_colorful


def is_in_gray_mask(img: MatLike, rect: Rect | None = None, threshold: int = 55, rgb_diff_threshold: int = 20,
                    percent_rate: float = 0.9) -> bool:
    """
    Determine if an image is near a gray mask overlay, useful for detecting dialog overlays at the bottom of a game.
    Slightly slower than is_colorful, but can recognize almost all dialogs accurately.

    Criteria:
    1. Count pixels where (all RGB < threshold) OR (all RGB > 255 - threshold)
       In game dialogs below, only text edge pixels have color values not below 50
    2. Count pixels where RGB differences are less than rgb_diff_threshold, to determine grayscale pixels (text surroundings become gray after image compression)

    Args:
        img: Input image (RGB format)
        rect: Crop area first
        threshold: Color threshold, if all RGB below or all above (255-this), considered near black/white
        rgb_diff_threshold: Color threshold, if max difference between RGB channels is less, considered grayscale
        percent_rate: Percentage threshold for satisfying pixels

    Returns:
        bool: True if near gray mask overlay, False if colorful
    """
    if img is None or img.size == 0:
        return False

    # See code.
    if rect is not None:
        img, _ = crop_image(img, rect)

    if img is None or img.size == 0:
        return False

    total = img.shape[0] * img.shape[1]

    # 1：
    cond1 = (np.all(img < threshold, axis=-1) | np.all(img > 255 - threshold, axis=-1))

    # 2：RGB （ -  < ）
    img_max = img.max(axis=-1)
    img_min = img.min(axis=-1)
    cond2 = (img_max - img_min) < rgb_diff_threshold

    # （）
    count = (cond1 | cond2).sum()
    # save_image(img, 'y:\\debug.png')
    percent = count / total
    log.debug(*log_pt('Gray mask image confidence [%2f]', percent))
    # is_colorful(img)

    return percent > percent_rate

import time
from dataclasses import dataclass

import cv2
import numpy as np
from cv2.typing import MatLike

from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.matcher.match_result import MatchResultList
from one_dragon.base.matcher.ocr.ocr_match_result import OcrMatchResult
from one_dragon.base.matcher.ocr.ocr_matcher import OcrMatcher
from one_dragon.utils import cal_utils, cv2_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log


@dataclass(frozen=True)
class OcrCacheEntry:
    """OCR缓存条目"""
    image_id: int  # ID
    image: MatLike  # ID
    ocr_result_list: list[OcrMatchResult]  # OCR
    create_time: float  # See code.
    color_range: list[list[int]] | None  # See code.
    rect: Rect | None = None  # See code.
    crop_first: bool = True  # See code.


class OcrService:
    """
    OCR服务
    - 提供缓存
    - 提供并发识别 (未实现)

    缺点：
    - 全图识别后，识别得到的文本无法按选定区域进行精准切割。
      - 例如 [图标]真实文本，会将图标错误识别成某些文本拼在一起，无法通过选择区域精准识别真实文本部分.
    """

    def __init__(
        self,
        ocr_matcher: OcrMatcher,
        max_cache_size: int = 5,
    ):
        """
        初始化OCR服务

        Args:
            ocr_matcher: OCR匹配器实例
            max_cache_size: 最大缓存条目数
        """
        self.ocr_matcher = ocr_matcher
        self.max_cache_size = max_cache_size

        # ：key=ID，value
        self._cache: dict[int, list[OcrCacheEntry]] = {}
        self._cache_list: list[OcrCacheEntry] = []

    def _clean_expired_cache(self) -> None:
        """
        清除过期缓存
        Returns:

        """
        while len(self._cache_list) > self.max_cache_size:
            oldest_entry = self._cache_list.pop(0)
            image_id = oldest_entry.image_id

            if image_id in self._cache:
                # image_id
                try:
                    self._cache[image_id].remove(oldest_entry)
                    # image_id ，
                    if not self._cache[image_id]:
                        self._cache.pop(image_id)
                except ValueError:
                    # ，，，。
                    pass

    def _apply_color_filter(self, image: MatLike, color_range: list[list[int]]) -> MatLike:
        """
        应用颜色过滤，最后返回RGB格式的黑白图，用于OCR。
        不返回原图颜色是因为，如果使用黑色过滤，最后得到会是一个全黑的图片，无法进行识别。

        Args:
            image: 输入图片
            color_range: 颜色范围 [[lower], [upper]]

        Returns:
            过滤后的图片
        """
        if color_range is None:
            return image

        # See code.
        mask = cv2.inRange(image, np.array(color_range[0]), np.array(color_range[1]))
        return cv2.cvtColor(mask, cv2.COLOR_GRAY2RGB)

    def _get_ocr_result_list_from_cache(
        self,
        image: MatLike,
        color_range: list[list[int]] | None = None,
        rect: Rect | None = None,
        crop_first: bool = True,
    ) -> OcrCacheEntry | None:
        """
        从缓存中获取OCR结果
        Args:
            image: 输入图片
            color_range: 颜色范围过滤 [[lower], [upper]]
            rect: 指定区域。识别结果后，筛选在指定区域中出现的结果，即文本所在的矩形有70%以上在指定区域内
            crop_first: 先裁剪再识别 用于从连续文本中只提取特定区域的文本

        Returns:
            缓存条目
        """
        image_id = id(image)
        cache_list = self._cache.get(image_id)
        if cache_list is None:
            return None

        for cache_entry in cache_list:
            # Python  ==  None
            if cache_entry.color_range != color_range:
                continue
            if cache_entry.crop_first != crop_first:
                continue
            if crop_first and cache_entry.rect != rect:
                continue
            return cache_entry

        return None

    def get_ocr_result_list(
        self,
        image: MatLike,
        color_range: list[list[int]] | None = None,
        rect: Rect | None = None,
        crop_first: bool = True,
        threshold: float = 0,
        merge_line_distance: float = -1,
    ) -> list[OcrMatchResult]:
        """
        获取全图OCR结果，优先从缓存获取

        Args:
            image: 输入图片
            color_range: 颜色范围过滤 [[lower], [upper]]
            rect: 指定区域。识别结果后，筛选在指定区域中出现的结果，即文本所在的矩形有70%以上在指定区域内
            crop_first: 先裁剪再识别 用于从连续文本中只提取指定区域的文本
            threshold: OCR阈值
            merge_line_distance: 行合并距离

        Returns:
            ocr_result_list: OCR识别结果列表
        """
        # See code.
        image_id = id(image)

        cache_entity = self._get_ocr_result_list_from_cache(
            image=image,
            color_range=color_range,
            rect=rect,
            crop_first=crop_first,
        )

        # See code.
        if cache_entity is not None:
            ocr_result_list = cache_entity.ocr_result_list
        else:
            # See code.
            processed_image = self._apply_color_filter(image, color_range)

            # OCR
            if crop_first and rect is not None:
                crop_image, crop_rect = cv2_utils.crop_image(processed_image, rect)
                bus = getattr(self.ocr_matcher, 'overlay_debug_bus', None)
                if bus is not None:
                    bus.set_crop_offset(crop_rect.x1, crop_rect.y1)
                ocr_result_list = self.ocr_matcher.ocr(
                    crop_image,
                    threshold,
                    merge_line_distance,
                )
                if bus is not None:
                    bus.reset_crop_offset()
                for ocr_result in ocr_result_list:
                    ocr_result.add_offset(crop_rect.left_top)
            else:
                ocr_result_list = self.ocr_matcher.ocr(processed_image, threshold, merge_line_distance)

            # See code.
            cache_entry = OcrCacheEntry(
                ocr_result_list=ocr_result_list,
                create_time=time.time(),
                color_range=color_range,
                image_id=image_id,
                image=image,
                rect=rect,
                crop_first=crop_first,
            )
            if image_id not in self._cache:
                self._cache[image_id] = []
            self._cache[image_id].append(cache_entry)
            self._cache_list.append(cache_entry)
            self._clean_expired_cache()

        if rect is not None:
            # See code.
            area_result_list: list[OcrMatchResult] = []

            for ocr_result in ocr_result_list:
                # See code.
                if cal_utils.cal_overlap_percent(ocr_result.rect, rect, base=ocr_result.rect) > 0.7:
                    area_result_list.append(ocr_result)

            return area_result_list
        else:
            return ocr_result_list

    def get_ocr_result_map(
        self,
        image: MatLike,
        color_range: list[list[int]] | None = None,
        rect: Rect | None = None,
        crop_first: bool = True,
        threshold: float = 0,
        merge_line_distance: float = -1,
    ) -> dict[str, MatchResultList]:
        """"
        获取全图OCR结果，优先从缓存获取

        Args:
            image: 输入图片
            color_range: 颜色范围过滤 [[lower], [upper]]
            rect: 指定区域。识别结果后，筛选在指定区域中出现的结果，即文本所在的矩形有70%以上在指定区域内
            crop_first: 先裁剪再识别 用于从连续文本中只提取特定区域的文本
            threshold: OCR阈值
            merge_line_distance: 行合并距离

        Returns:
            ocr_result_map: key=识别文本 value=识别结果列表
        """
        ocr_result_list = self.get_ocr_result_list(
            image=image,
            color_range=color_range,
            rect=rect,
            crop_first=crop_first,
            threshold=threshold,
            merge_line_distance=merge_line_distance
        )
        return self.convert_list_to_map(ocr_result_list)

    def convert_list_to_map(self, ocr_result_list: list[OcrMatchResult]) -> dict[str, MatchResultList]:
        """
        转换OCR识别结果 list -> map
        Args:
            ocr_result_list: OCR识别结果列表

        Returns:
            ocr_result_map: key=识别文本 value=识别结果列表
        """
        result_map: dict[str, MatchResultList] = {}
        for mr in ocr_result_list:
            word: str = mr.data
            if word not in result_map:
                result_map[word] = MatchResultList(only_best=False)
            result_map[word].append(mr, auto_merge=False)
        return result_map

    def find_text_in_area(
        self,
        image: MatLike,
        rect: Rect,
        crop_first: bool,
        target_text: str,
        color_range: list[list[int]] = None,
        threshold: float = 0.6
    ) -> bool:
        """
        在指定区域内查找目标文本

        Args:
            image: 输入图片
            rect: 目标区域
            crop_first: 先裁剪再识别 用于从连续文本中只提取特定区域的文本
            target_text: 要查找的文本
            color_range: 颜色范围过滤
            threshold: 文本匹配阈值

        Returns:
            是否找到目标文本
        """
        ocr_result_list: list[OcrMatchResult] = self.get_ocr_result_list(
            image=image,
            rect=rect,
            crop_first=crop_first,
            color_range=color_range,
        )
        ocr_word_list: list[str] = [i.data for i in ocr_result_list]

        target_word = gt(target_text, 'game')
        target_idx = str_utils.find_best_match_by_difflib(target_word, ocr_word_list, cutoff=threshold)
        return target_idx is not None and target_idx >= 0

    def clear_cache(self) -> None:
        """清空所有缓存"""
        self._cache.clear()
        log.debug(*log_nt('OCR cache cleared'))

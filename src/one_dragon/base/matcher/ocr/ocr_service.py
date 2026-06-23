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
from one_dragon.i18n.ocr_text import ocr_text
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log


@dataclass(frozen=True)
class OcrCacheEntry:
    """OCR"""
    image_id: int  # ID
    image: MatLike  # ID
    ocr_result_list: list[OcrMatchResult]  # OCR
    create_time: float  # See code.
    color_range: list[list[int]] | None  # See code.
    rect: Rect | None = None  # See code.
    crop_first: bool = True  # See code.


class OcrService:
    """
    OCR Service
    - Provides caching
    - Provides concurrent recognition (not implemented)

    Disadvantages:
    - After full-image recognition, the recognized text cannot be accurately segmented by the selected region.
      - For example, [icon]real text: the icon might be misrecognized as some text concatenated together, making it impossible to accurately recognize the real text part by selecting the region.
    """

    def __init__(
        self,
        ocr_matcher: OcrMatcher,
        max_cache_size: int = 5,
    ):
        """
        OCR

        Args:
            ocr_matcher: OCR
            max_cache_size:
        """
        self.ocr_matcher = ocr_matcher
        self.max_cache_size = max_cache_size

        # ：key=ID，value
        self._cache: dict[int, list[OcrCacheEntry]] = {}
        self._cache_list: list[OcrCacheEntry] = []

    def _clean_expired_cache(self) -> None:
        """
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
        Apply color filter, finally return an RGB-format grayscale image for OCR.
        The original color is not returned because if black filter is used, the result would be a completely black image, which cannot be recognized.

        Args:
            image: Input image
            color_range: Color range [[lower], [upper]]

        Returns:
            Filtered image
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
        Retrieve OCR result from cache
        Args:
            image: Input image
            color_range: Color range filter [[lower], [upper]]
            rect: Specified region. After recognition, filter results appearing in the specified region, i.e., the rectangle containing the text must be over 70% within the specified region
            crop_first: Crop first then recognize, used to extract text from a specific area in continuous text

        Returns:
            Cache entry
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
        Get full-image OCR result, preferentially from cache

        Args:
            image: Input image
            color_range: Color range filter [[lower], [upper]]
            rect: Specified region. After recognition, filter results appearing in the specified region, i.e., the rectangle containing the text must be over 70% within the specified region
            crop_first: Crop first then recognize, used to extract text from a specific area in continuous text
            threshold: OCR threshold
            merge_line_distance: Line merging distance

        Returns:
            ocr_result_list: List of OCR recognition results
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
        """
        Get full-image OCR result, preferentially from cache

        Args:
            image: Input image
            color_range: Color range filter [[lower], [upper]]
            rect: Specified region. After recognition, filter results appearing in the specified region, i.e., the rectangle containing the text must be over 70% within the specified region
            crop_first: Crop first then recognize, used to extract text from a specific area in continuous text
            threshold: OCR threshold
            merge_line_distance: Line merging distance

        Returns:
            ocr_result_map: key=recognized text, value=list of recognition results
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
        OCR list -> map
        Args:
            ocr_result_list: OCR

        Returns:
            ocr_result_map: key= value=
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
        Args:
            image: 
            rect: 
            crop_first:  
            target_text: 
            color_range: 
            threshold: 

        Returns:
        """
        ocr_result_list: list[OcrMatchResult] = self.get_ocr_result_list(
            image=image,
            rect=rect,
            crop_first=crop_first,
            color_range=color_range,
        )
        ocr_word_list: list[str] = [i.data for i in ocr_result_list]

        target_word = ocr_text(target_text)
        target_idx = str_utils.find_best_match_by_difflib(target_word, ocr_word_list, cutoff=threshold)
        return target_idx is not None and target_idx >= 0

    def clear_cache(self) -> None:
        """Clear all caches"""
        self._cache.clear()
        log.debug(*log_nt('OCR cache cleared'))

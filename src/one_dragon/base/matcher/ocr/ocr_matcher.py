from collections.abc import Callable

from cv2.typing import MatLike

from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.matcher.match_result import MatchResultList
from one_dragon.base.matcher.ocr.ocr_match_result import OcrMatchResult


class OcrMatcher:

    def __init__(self):
        pass

    def update_use_gpu(self, use_gpu: bool) -> None:
        """
        gpu
        Args:
            use_gpu: gpu
        """
        pass

    def is_use_gpu(self) -> bool:
        """
        gpu
        Returns:
            gpu
        """
        return False

    def init_model(
            self,
            download_by_github: bool = True,
            download_by_gitee: bool = False,
            download_by_mirror_chan: bool = False,
            proxy_url: str | None = None,
            ghproxy_url: str | None = None,
            skip_if_existed: bool = True,
            progress_callback: Callable[[float, str], None] | None = None
    ) -> bool:
        raise NotImplementedError('由具体的OCR实现提供')

    def run_ocr_single_line(self, image: MatLike, threshold: float | None = None, strict_one_line: bool = True) -> str:
        """
        :param image: 
        :param threshold: 
        :param strict_one_line: True False
        :return:
        """
        raise NotImplementedError('由具体的OCR实现提供')

    def run_ocr(self, image: MatLike, threshold: float | None = None,
                merge_line_distance: float = -1) -> dict[str, MatchResultList]:
        """
        OCR 
        :param image: 
        :param threshold: 
        :param merge_line_distance:  -1  
        :return: {key_word: []}
        """
        raise NotImplementedError('由具体的OCR实现提供')

    def ocr(
            self,
            image: MatLike,
            threshold: float = 0,
            merge_line_distance: float = -1,
    ) -> list[OcrMatchResult]:
        """
        OCR 

        Args:
            image: 
            threshold: 
            merge_line_distance:  -1  

        Returns:
            ocr_result_list:
        """
        raise NotImplementedError('由具体的OCR实现提供')

    def crop_and_run_ocr(
            self,
            image: MatLike,
            rect: Rect,
            threshold: float = 0,
            merge_line_distance: float = -1,
    ) -> dict[str, MatchResultList]:
        """
        OCR  overlay 
        :param image: 
        :param rect: 
        :param threshold: 
        :param merge_line_distance:  -1
        :return: {key_word: []}
        """
        from one_dragon.utils import cv2_utils
        part = cv2_utils.crop_image_only(image, rect)
        bus = getattr(self, 'overlay_debug_bus', None)
        if bus is not None:
            bus.set_crop_offset(rect.x1, rect.y1)
        try:
            result = self.run_ocr(part, threshold, merge_line_distance)
        finally:
            if bus is not None:
                bus.reset_crop_offset()
        return result
